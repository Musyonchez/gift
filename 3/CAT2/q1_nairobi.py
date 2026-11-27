"""CAT 2, Question 1: visualising and decomposing Nairobi daily weather.  Run: python q1_nairobi.py"""
import glob, os, warnings
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from statsmodels.tsa.seasonal import STL, MSTL
warnings.filterwarnings("ignore")
np.random.seed(42)
os.makedirs("figs", exist_ok=True)

# ---------------- ingestion and preprocessing
raw = pd.read_csv(glob.glob("../data/nairobi/*.csv")[0], parse_dates=["datetime"]).set_index("datetime").sort_index()
full = pd.date_range(raw.index.min(), raw.index.max(), freq="D")
print("Rows:", len(raw), "| span:", raw.index.min().date(), "to", raw.index.max().date())
print("Missing dates:", len(full.difference(raw.index)), "| duplicated dates:", raw.index.duplicated().sum())
print("Columns with missing values:", raw.isna().sum()[lambda s: s > 0].to_dict())
df = raw.reindex(full)
for c in ["temp", "dew"]:
    df[c] = (df[c] - 32) * 5 / 9                       # file is in Fahrenheit
df["precip_mm"] = df["precip"] * 25.4                  # and inches
df[["temp", "dew", "humidity", "precip_mm"]] = df[["temp", "dew", "humidity", "precip_mm"]].interpolate("time")
print(df[["temp", "dew", "humidity", "precip_mm"]].describe().round(2).to_string())
t = df["temp"]

# ---------------- 1. sequence and lag diagnostics
roll = t.rolling(31, center=True, min_periods=15)
med, q25, q75, mean = roll.median(), roll.quantile(.25), roll.quantile(.75), roll.mean()
rain30 = df.precip_mm.rolling(30, min_periods=15).sum()
fig, ax = plt.subplots(4, 1, figsize=(11, 11), sharex=True)
ax[0].plot(t, lw=.8, color="grey", label="daily mean"); ax[0].plot(mean, color="crimson", label="31-day rolling mean")
ax[0].fill_between(t.index, q25, q75, alpha=.3, color="orange", label="31-day rolling IQR"); ax[0].set_ylabel("Temperature (C)"); ax[0].legend()
ax[1].bar(df.index, df.precip_mm, color="steelblue", label="daily"); a2 = ax[1].twinx(); a2.plot(rain30, color="navy"); a2.set_ylabel("30-day total (mm)"); ax[1].set_ylabel("Daily rain (mm)")
for a in ax[:2]:
    for s, e, lab in [("2024-10-01", "2024-12-31", "short rains"), ("2025-03-01", "2025-05-14", "long rains")]:
        a.axvspan(pd.Timestamp(s), pd.Timestamp(e), color="green", alpha=.08)
ax[2].plot(df.humidity, lw=.8); ax[2].plot(df.humidity.rolling(31, center=True, min_periods=15).mean(), color="crimson"); ax[2].set_ylabel("Humidity (%)")
ax[3].plot(df.dew, lw=.8); ax[3].plot(df.dew.rolling(31, center=True, min_periods=15).mean(), color="crimson"); ax[3].set_ylabel("Dew point (C)")
ax[0].set_title("Figure 1: Nairobi daily weather (green bands = conventional rainy seasons)")
plt.tight_layout(); plt.savefig("figs/q1_fig1_sequence.png", dpi=150); plt.close()

fig, ax = plt.subplots(2, 2, figsize=(9, 8))
print("\nLag-k diagnostics (temperature)")
for a, k in zip(ax.ravel(), [1, 7, 30, 365]):
    pair = pd.concat([t.shift(k), t], axis=1).dropna()
    r = pair.corr().iloc[0, 1] if len(pair) > 2 else np.nan
    print(f"  k={k:3d}: usable pairs={len(pair):3d}  correlation={'undefined' if np.isnan(r) else round(r, 3)}")
    a.scatter(pair.iloc[:, 0], pair.iloc[:, 1], s=10 if len(pair) > 2 else 60, alpha=.6)
    a.set_title(f"lag {k}: n={len(pair)}" + ("" if np.isnan(r) else f", r={r:.2f}")); a.set_xlabel("y(t-k)"); a.set_ylabel("y(t)")
plt.suptitle("Figure 2: Lag scatter matrix of daily mean temperature"); plt.tight_layout(); plt.savefig("figs/q1_fig2_lags.png", dpi=150); plt.close()

monthly = df.resample("MS").agg({"temp": "mean", "dew": "mean", "humidity": "mean", "precip_mm": "sum"})
monthly["days"] = df.temp.resample("MS").count(); monthly["rain_days"] = (df.precip_mm > 1).resample("MS").sum()
print("\nMonthly summary (first and last months are partial)\n", monthly.round(1).to_string())
print("Total rain in the file: %.0f mm" % df.precip_mm.sum())

# regime shifts: binary segmentation for changes in mean, accepted only if BIC improves
def segment(x, lo, hi, found, min_len=30):
    s = x[lo:hi]; n = len(s)
    if n < 2 * min_len: return
    sse0 = ((s - s.mean()) ** 2).sum()
    cands = [(((s[:i] - s[:i].mean()) ** 2).sum() + ((s[i:] - s[i:].mean()) ** 2).sum(), i) for i in range(min_len, n - min_len + 1)]
    sse1, i = min(cands)
    # effective sample size correction for AR(1) autocorrelation, so persistence is not mistaken for shifts
    res = np.r_[s[:i] - s[:i].mean(), s[i:] - s[i:].mean()]
    rho = np.corrcoef(res[1:], res[:-1])[0, 1]; neff = n * (1 - rho) / (1 + rho)
    if neff * np.log(sse0 / sse1) > 2 * np.log(max(neff, 3)):
        found.append(lo + i); segment(x, lo, lo + i, found); segment(x, lo + i, hi, found)

for col in ["temp", "dew"]:
    cps = []; segment(df[col].values, 0, len(df), cps); cps.sort(); edges = [0] + cps + [len(df)]
    print(f"\nRegime (mean) shifts in {col}:")
    for a_, b_ in zip(edges[:-1], edges[1:]):
        print(f"  {df.index[a_].date()} to {df.index[b_-1].date()}: mean {df[col].iloc[a_:b_].mean():.2f}")

# ---------------- 2. STL written from first principles
def loess(x, y, xout, window, degree=1, rw=None):
    """Local regression with tricube kernel weights times optional robustness weights."""
    x, y = np.asarray(x, float), np.asarray(y, float); rw = np.ones_like(y) if rw is None else rw
    n = len(x); q = min(window, n); out = np.empty(len(xout))
    for j, x0 in enumerate(xout):
        d = np.abs(x - x0); idx = np.argpartition(d, q - 1)[:q]; h = d[idx].max()
        if window > n: h *= window / n
        h = max(h, 1e-12) * 1.0001
        w = (1 - np.clip(d[idx] / h, 0, 1) ** 3) ** 3 * rw[idx]
        if w.sum() <= 0: w = np.ones_like(w)
        xi, yi = x[idx], y[idx]; xm = np.average(xi, weights=w); ym = np.average(yi, weights=w)
        sxx = np.sum(w * (xi - xm) ** 2)
        out[j] = ym + (np.sum(w * (xi - xm) * (yi - ym)) / sxx * (x0 - xm) if degree == 1 and sxx > 1e-10 else 0.0)
    return out

def odd(v):
    v = int(np.ceil(v)); return v if v % 2 else v + 1

def moving_avg(x, k):
    return np.convolve(x, np.ones(k) / k, mode="valid")

def my_stl(y, period, s_window=11, t_window=None, inner=2, outer=5):
    y = np.asarray(y, float); n = len(y); tt = np.arange(n)
    t_window = t_window or odd(1.5 * period / (1 - 1.5 / s_window)); l_window = odd(period)
    trend, season, rw = np.zeros(n), np.zeros(n), np.ones(n)
    for o in range(outer + 1):
        for _ in range(inner):
            detr = y - trend
            C = np.empty(n + 2 * period)                       # cycle-subseries smoothing, extended one period each side
            for p in range(period):
                idx = np.arange(p, n, period); k = np.arange(len(idx))
                C[p::period][:len(idx) + 2] = loess(k, detr[idx], np.arange(-1, len(idx) + 1), s_window, 1, rw[idx])
            L = moving_avg(moving_avg(moving_avg(C, period), period), 3)   # low-pass filter
            L = loess(tt, L, tt, l_window, 1)
            season = C[period:period + n] - L
            trend = loess(tt, y - season, tt, t_window, 1, rw)
        resid = y - trend - season
        if o < outer:                                          # Tukey biweight robustness weights
            h = 6 * np.median(np.abs(resid))
            rw = (1 - np.clip(np.abs(resid) / h, 0, 1) ** 2) ** 2
    return trend, season, y - trend - season, rw

def my_mstl(y, periods=(7, 183), s_windows=(11, 15), iterate=2, inner=2, outer=5):
    y = np.asarray(y, float); S = {p: np.zeros(len(y)) for p in periods}; deseas = y.copy()
    for _ in range(iterate):
        for p, sw in zip(periods, s_windows):
            deseas = deseas + S[p]
            tr, S[p], _, _ = my_stl(deseas, p, sw, inner=inner, outer=outer)
            deseas = deseas - S[p]
    return tr, S, y - tr - sum(S.values())

def strength(trend, season, resid):
    FT = max(0, 1 - np.var(resid) / np.var(trend + resid)); FS = max(0, 1 - np.var(resid) / np.var(season + resid))
    return FT, FS

tr7, s7, r7, w7 = my_stl(t.values, 7, 11)
lib = STL(t, period=7, seasonal=11, robust=True).fit()
print("\n=== Check: own STL vs statsmodels STL (period 7, s.window 11) ===")
for nm, a_, b_ in [("trend", tr7, lib.trend), ("seasonal", s7, lib.seasonal), ("remainder", r7, lib.resid)]:
    print(f"  {nm:9s} correlation {np.corrcoef(a_, b_)[0,1]:.4f}  mean abs diff {np.mean(np.abs(a_-b_)):.4f} C")
FT, FS = strength(tr7, s7, r7); print("  weekly STL: F_T=%.3f F_S=%.3f; days with robustness weight < 0.5: %d" % (FT, FS, (w7 < .5).sum()))

mt, mS, mr = my_mstl(t.values)
mlib = MSTL(t, periods=(7, 183), windows=(11, 15), stl_kwargs={"robust": True}).fit()
print("MSTL(7,183): own vs statsmodels trend correlation %.3f, remainder correlation %.3f" % (np.corrcoef(mt, mlib.trend)[0, 1], np.corrcoef(mr, mlib.resid)[0, 1]))
for p in (7, 183):
    FTp, FSp = strength(mt, mS[p], mr); print(f"  period {p:3d}: F_T={FTp:.3f} F_S={FSp:.3f} seasonal amplitude={np.ptp(mS[p]):.2f} C")
fig, ax = plt.subplots(5, 1, figsize=(11, 11), sharex=True)
for a, (nm, v) in zip(ax, [("Observed", t.values), ("Trend", mt), ("Season (7)", mS[7]), ("Season (183)", mS[183]), ("Remainder", mr)]):
    a.plot(t.index, v, lw=.9); a.set_ylabel(nm)
ax[0].set_title("Figure 3: MSTL of daily mean temperature (own implementation, robust)"); plt.tight_layout(); plt.savefig("figs/q1_fig3_mstl.png", dpi=150); plt.close()

# robustness demonstration with injected spikes
spiked = t.values.copy(); where = [100, 101, 102]; spiked[where] += 8
base_r = my_stl(t.values, 7, 11, outer=5)[0]; base_n = my_stl(t.values, 7, 11, outer=0)[0]
sp_r = my_stl(spiked, 7, 11, outer=5)[0]; sp_n = my_stl(spiked, 7, 11, outer=0)[0]
print("\nInjected +8 C spike on 3 days: largest trend distortion  non-robust %.3f C, robust %.3f C" % (np.abs(sp_n - base_n).max(), np.abs(sp_r - base_r).max()))
fig, ax = plt.subplots(figsize=(10, 3.8)); sl = slice(60, 150)
ax.plot(t.index[sl], sp_n[sl] - base_n[sl], label="non-robust (outer=0)"); ax.plot(t.index[sl], sp_r[sl] - base_r[sl], label="robust (outer=5)")
ax.set_title("Figure 4: Change in trend caused by an artificial 3-day spike"); ax.set_ylabel("C"); ax.legend(); plt.tight_layout(); plt.savefig("figs/q1_fig4_robust.png", dpi=150); plt.close()

# ---------------- 3. additive vs log-additive, variance attribution, sensitivity
print("\n=== Does variance grow with the level? (31-day windows) ===")
for col in ["humidity", "dew"]:
    m_ = df[col].rolling(31).mean(); s_ = df[col].rolling(31).std()
    blocks = [(df[col].iloc[i:i + 30].mean(), df[col].iloc[i:i + 30].std()) for i in range(0, 360, 30)]
    b = np.array(blocks); slope = np.polyfit(np.log(b[:, 0]), np.log(b[:, 1]), 1)[0]
    print(f"  {col:8s}: corr(rolling mean, rolling sd) = {m_.corr(s_):+.3f}; slope of log(sd) on log(mean) over 12 blocks = {slope:+.2f} (log transform is ideal near +1)")

rows = []; resid_store = {}
for col in ["humidity", "dew"]:
    for form in ["additive", "log-additive"]:
        v = df[col].values if form == "additive" else np.log(df[col].values)
        tr, ss, rr, _ = my_stl(v, 7, 11); ft, fs = strength(tr, ss, rr)
        mt_, mS_, mr_ = my_mstl(v)
        fitted_scale = v - mr_
        fit = fitted_scale if form == "additive" else np.exp(fitted_scale)
        err = df[col].values - fit
        level = fit
        het = np.corrcoef(level, np.abs(err if form == "additive" else mr_))[0, 1]
        rows.append((col, form, ft, fs, strength(mt_, mS_[7], mr_)[0], strength(mt_, mS_[7], mr_)[1], strength(mt_, mS_[183], mr_)[1], np.sqrt(np.mean(err ** 2)), het))
        resid_store[(col, form)] = (fit, mr_)
tab = pd.DataFrame(rows, columns=["series", "model", "F_T (STL7)", "F_S (STL7)", "F_T (MSTL)", "F_S weekly", "F_S 183", "RMSE original units", "corr(level,|resid|)"])
print(tab.round(3).to_string(index=False)); tab.round(4).to_csv("q1_variance_attribution.csv", index=False)
fig, ax = plt.subplots(2, 2, figsize=(10, 7))
for a, (key, (fit, rr)) in zip(ax.ravel(), resid_store.items()):
    a.scatter(fit, rr, s=8, alpha=.5); a.axhline(0, color="k", lw=.7); a.set_title(f"{key[0]}, {key[1]}"); a.set_xlabel("fitted (original units)"); a.set_ylabel("remainder (model scale)")
plt.suptitle("Figure 5: Remainder against fitted level"); plt.tight_layout(); plt.savefig("figs/q1_fig5_resid.png", dpi=150); plt.close()

print("\n=== Sensitivity of F_T and F_S (humidity, additive) ===")
sens = []
for p in (7, 183):
    for sw in [7, 11, 15, 25, 35, 101]:
        tr, ss, rr, _ = my_stl(df.humidity.values, p, sw); sens.append((p, "s.window", sw, *strength(tr, ss, rr)))
    for inner, outer in [(1, 0), (2, 0), (5, 0), (1, 5), (2, 1), (2, 5), (2, 15), (5, 15)]:
        tr, ss, rr, _ = my_stl(df.humidity.values, p, 11, inner=inner, outer=outer); sens.append((p, "inner/outer", f"{inner}/{outer}", *strength(tr, ss, rr)))
sens = pd.DataFrame(sens, columns=["period", "setting", "value", "F_T", "F_S"])
print(sens.round(3).to_string(index=False)); sens.round(4).to_csv("q1_sensitivity.csv", index=False)
fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
for a, p in zip(ax, (7, 183)):
    d_ = sens[(sens.period == p) & (sens.setting == "s.window")]
    a.plot(d_.value.astype(int), d_.F_T, "o-", label="F_T"); a.plot(d_.value.astype(int), d_.F_S, "s-", label="F_S"); a.set_title(f"period {p}"); a.set_xlabel("s.window"); a.set_ylim(0, 1); a.legend()
plt.suptitle("Figure 6: Sensitivity to the seasonal smoothing window"); plt.tight_layout(); plt.savefig("figs/q1_fig6_sensitivity.png", dpi=150); plt.close()

# ---------------- the identifiable decomposition (weekly period) and a low-parameter check on the semi-annual cycle
fig, ax = plt.subplots(5, 1, figsize=(11, 10), sharex=True)
for a, (nm, v) in zip(ax, [("Observed", t.values), ("Trend", tr7), ("Season (7)", s7), ("Remainder", r7), ("Robustness weight", w7)]):
    a.plot(t.index, v, lw=.9); a.set_ylabel(nm)
ax[0].set_title("Figure 7: Weekly STL of daily mean temperature (own implementation, robust)"); plt.tight_layout(); plt.savefig("figs/q1_fig7_stl7.png", dpi=150); plt.close()

print("\n=== Harmonic regression check (few parameters, one year of data) ===")
day = np.arange(len(df)); doy = df.index.dayofyear.values
def harm_r2(v, periods, trend=False):
    X = [np.ones(len(v))] + ([day] if trend else []) + [f(2 * np.pi * day / P) for P in periods for f in (np.sin, np.cos)]
    X = np.column_stack(X); e = v - X @ np.linalg.lstsq(X, v, rcond=None)[0]; return 1 - e.var() / v.var()
for col in ["temp", "dew", "humidity", "precip_mm"]:
    v = df[col].rolling(15, center=True, min_periods=1).mean().values if col == "precip_mm" else df[col].values
    print(f"  {col:9s} R^2: annual wave {harm_r2(v, [365.25]):.3f} | half-year wave {harm_r2(v, [182.625]):.3f} | both {harm_r2(v, [365.25, 182.625]):.3f}" + ("  (15-day smoothed rain)" if col == "precip_mm" else ""))
