"""CAT 2, Question 2: stationarity, (fractional) differencing, ACF/PACF.  Run: python q2_delhi.py"""
import os, warnings
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.special import gammaln, gammasgn
from statsmodels.tsa.stattools import adfuller, kpss, zivot_andrews, pacf, acf
from statsmodels.tsa.arima_process import ArmaProcess
warnings.filterwarnings("ignore")
rng = np.random.default_rng(42)
os.makedirs("figs", exist_ok=True)

# ---------------- data
tr = pd.read_csv("../data/delhi/DailyDelhiClimateTrain.csv", parse_dates=["date"])
te = pd.read_csv("../data/delhi/DailyDelhiClimateTest.csv", parse_dates=["date"])
both = pd.concat([tr, te])
print("Train rows %d, test rows %d, duplicated dates: %s" % (len(tr), len(te), list(both.date[both.date.duplicated()].dt.date)))
print(both[both.date.duplicated(keep=False)].to_string(index=False))
df = both.drop_duplicates("date", keep="last").set_index("date").sort_index().asfreq("D")
print("Combined: %d days, %s to %s, missing days %d" % (len(df), df.index[0].date(), df.index[-1].date(), df.meantemp.isna().sum()))
bad = (df.meanpressure < 960) | (df.meanpressure > 1050)
print("Impossible pressure values (outside 960-1050 hPa): %d" % bad.sum()); print(df.meanpressure[bad].round(2).to_string())
press_raw = df.meanpressure.copy()
df["meanpressure"] = df.meanpressure.mask(bad).interpolate("time")

fig, ax = plt.subplots(3, 1, figsize=(11, 8), sharex=True)
ax[0].plot(df.meantemp, lw=.8); ax[0].set_ylabel("meantemp (C)")
ax[1].plot(press_raw, lw=.8, color="firebrick"); ax[1].set_ylabel("pressure, raw")
ax[2].plot(df.meanpressure, lw=.8, color="darkgreen"); ax[2].set_ylabel("pressure, cleaned")
ax[0].set_title("Figure 1: Delhi daily series"); plt.tight_layout(); plt.savefig("figs/q2_fig1_series.png", dpi=150); plt.close()

# ---------------- 1. unit root tests
def maic_lag(y, kmax):
    """Ng-Perron (2001) modified AIC lag choice for ADF with a constant (GLS-free OLS version, common sample)."""
    y = np.asarray(y, float); dy = np.diff(y); n = len(dy); best = None
    for k in range(kmax + 1):
        Y = dy[kmax:]; X = [np.ones(n - kmax), y[kmax:-1]] + [dy[kmax - i:n - i] for i in range(1, k + 1)]
        X = np.column_stack(X); b = np.linalg.lstsq(X, Y, rcond=None)[0]; e = Y - X @ b; T = len(Y); s2 = e @ e / T
        ylag = y[kmax:-1] - y[kmax:-1].mean(); tau = b[1] ** 2 * (ylag @ ylag) / s2
        val = np.log(s2) + 2 * (tau + k) / T
        if best is None or val < best[0]: best = (val, k)
    return best[1]

def unit_root(s, name):
    s = s.dropna().values; kmax = int(12 * (len(s) / 100) ** .25); rows = []
    for lab, res in [("BIC", adfuller(s, maxlag=kmax, autolag="BIC")), ("AIC", adfuller(s, maxlag=kmax, autolag="AIC"))]:
        rows.append((name, f"ADF-{lab} (const)", res[2], res[0], res[1]))
    k = maic_lag(s, kmax); res = adfuller(s, maxlag=k, autolag=None); rows.append((name, "ADF-MAIC (const)", k, res[0], res[1]))
    res = adfuller(s, maxlag=kmax, autolag="BIC", regression="ct"); rows.append((name, "ADF-BIC (const+trend)", res[2], res[0], res[1]))
    for reg in ["c", "ct"]:
        st, p, lags, _ = kpss(s, regression=reg, nlags="auto"); rows.append((name, f"KPSS ({'level' if reg=='c' else 'trend'})", lags, st, p))
    return rows

rows = []
for c in ["meantemp", "meanpressure"]:
    rows += unit_root(df[c], c)
rows += unit_root(press_raw, "meanpressure RAW (with bad values)")
tab = pd.DataFrame(rows, columns=["series", "test", "lags", "statistic", "p_value"])
print("\n=== Unit-root and stationarity tests (KPSS p-values are bounded to [0.01, 0.10]) ===")
print(tab.round(4).to_string(index=False)); tab.round(5).to_csv("q2_unit_root_tests.csv", index=False)

print("\nZivot-Andrews (unit root vs one break in level):")
for c in ["meantemp", "meanpressure"]:
    st, p, _, lag, idx = zivot_andrews(df[c].values, maxlag=15, regression="c", autolag="BIC")
    print(f"  {c}: stat={st:.3f} p={p:.4f} break at {df.index[idx].date()}")
doy = 2 * np.pi * df.index.dayofyear / 365.25
H = np.column_stack([np.ones(len(df))] + [f(k * doy) for k in (1, 2) for f in (np.sin, np.cos)] + [np.arange(len(df))])
print("\nAfter removing annual harmonics + linear trend:")
deseas = {}
for c in ["meantemp", "meanpressure"]:
    b = np.linalg.lstsq(H, df[c].values, rcond=None)[0]; e = pd.Series(df[c].values - H @ b, index=df.index); deseas[c] = e
    a = adfuller(e, maxlag=25, autolag="BIC"); k_ = kpss(e, nlags="auto")
    print(f"  {c}: ADF p={a[1]:.4g}; KPSS stat={k_[0]:.3f} p={k_[1]:.3f}; lag-1 autocorrelation={e.autocorr(1):.3f}; seasonal R^2={1-e.var()/df[c].var():.3f}")

print("\n=== Monte Carlo: how often each test rejects at 5% (500 replications, n=1500) ===")
def sim(kind, n=1500):
    e = rng.standard_normal(n + 200)
    if kind == "random walk (unit root)": return np.cumsum(e)[200:]
    phi = .98 if kind.startswith("near") else .5
    x = np.empty_like(e); x[0] = e[0]
    for i in range(1, len(e)): x[i] = phi * x[i - 1] + e[i]
    x = x[200:]
    if kind == "AR(0.5) + level break": x = x + 4 * (np.arange(n) > n // 2)
    if kind == "AR(0.5) + linear trend": x = x + 0.004 * np.arange(n)
    return x
mc = []
for kind in ["AR(0.5) stationary", "near unit root phi=0.98", "random walk (unit root)", "AR(0.5) + level break", "AR(0.5) + linear trend"]:
    c = np.zeros(4)
    for _ in range(500):
        x = sim(kind); a = adfuller(x, maxlag=5, autolag=None)[1] < .05; k_ = kpss(x, nlags="auto")[1] < .05
        c += [a, k_, (not a) and k_, a and k_]
    mc.append((kind, *(c / 500)))
mc = pd.DataFrame(mc, columns=["process", "ADF rejects unit root", "KPSS rejects stationarity", "ADF keeps & KPSS rejects", "both reject"])
print(mc.round(3).to_string(index=False)); mc.to_csv("q2_monte_carlo.csv", index=False)

# ---------------- 2. fractional differencing (explicit weights)
def frac_weights(d, threshold=1e-3, max_len=1000):
    """w_0=1, w_k = -w_{k-1}(d-k+1)/k : the coefficients (-1)^k C(d,k) of (1-B)^d, truncated once |w_k| < threshold."""
    w = [1.0]
    for k in range(1, max_len):
        nxt = -w[-1] * (d - k + 1) / k
        if abs(nxt) < threshold: break
        w.append(nxt)
    return np.array(w)

def gamma_weights(d, K):
    k = np.arange(K); a = d - k + 1
    return (-1.0) ** k * gammasgn(a) * np.exp(gammaln(d + 1) - gammaln(k + 1) - gammaln(a))

def frac_diff(x, d, threshold=1e-3):
    w = frac_weights(d, threshold); x = np.asarray(x, float)
    return np.convolve(x, w, mode="valid"), len(w)

print("\nCheck recursion against the Gamma-function formula, d=0.4, first 6 weights:")
print("  recursion:", np.round(frac_weights(.4)[:6], 6)); print("  gamma    :", np.round(gamma_weights(.4, 6), 6))
print("  max difference over 50 terms: %.2e" % np.abs(frac_weights(.4, 0, 50) - gamma_weights(.4, 50)).max())

def evaluate(x, y_orig, label, lost):
    a = adfuller(x, maxlag=25, autolag="BIC"); k_ = kpss(x, nlags="auto")
    return (label, len(x), lost, k_[0], k_[1], a[1], np.corrcoef(x, y_orig[-len(x):])[0, 1], pd.Series(x).autocorr(1))

cols = ["transform", "n", "obs lost", "KPSS stat", "KPSS p", "ADF p", "corr with original", "lag-1 ac"]
dstar = {}
fd_curves = {}
for c in ["meantemp", "meanpressure"]:
    y = df[c].values
    base = [evaluate(y, y, "original (d=0)", 0), evaluate(np.diff(y), y, "(1-B) first difference", 1), evaluate(y[365:] - y[:-365], y, "(1-B^365) seasonal", 365)]
    grid = []
    for d in np.round(np.arange(0.05, 1.0001, 0.05), 2):
        x, L = frac_diff(y, d); grid.append((d,) + evaluate(x, y, f"frac d={d:.2f}", L - 1)[1:])
    grid = pd.DataFrame(grid, columns=["d"] + cols[1:]); fd_curves[c] = grid
    ok = grid[grid["KPSS p"] > .05]; d_s = float(ok.d.iloc[0]) if len(ok) else np.nan
    # refine to 0.01
    for d in np.round(np.arange(d_s - 0.049, d_s + 0.001, 0.01), 2):
        if d > 0 and kpss(frac_diff(y, d)[0], nlags="auto")[1] > .05: d_s = float(d); break
    dstar[c] = d_s; x, L = frac_diff(y, d_s)
    out = pd.DataFrame(base + [evaluate(x, y, f"frac d*={d_s:.2f}", L - 1)], columns=cols)
    print(f"\n--- {c}: minimum d with KPSS non-rejection (window threshold 1e-3): d* = {d_s:.2f}")
    print(out.round(4).to_string(index=False)); out.round(5).to_csv(f"q2_differencing_{c}.csv", index=False)
    print("  grid:\n", grid[["d", "KPSS stat", "KPSS p", "ADF p", "corr with original", "obs lost"]].iloc[::2].round(3).to_string(index=False))
    print("  Sensitivity of d* to the weight threshold:")
    for th in [1e-2, 1e-3, 5e-4]:
        found = next((d for d in np.round(np.arange(0.01, 1.01, 0.01), 2) if kpss(frac_diff(y, d, th)[0], nlags="auto")[1] > .05), None)
        print(f"    threshold {th:g}: d*={found}  window={len(frac_weights(found, th)) if found else None}")

def gph(x, power=0.5):
    """Geweke-Porter-Hudak log-periodogram regression estimate of d."""
    x = np.asarray(x) - np.mean(x); n = len(x); m = int(n ** power)
    I = np.abs(np.fft.fft(x)[1:m + 1]) ** 2 / (2 * np.pi * n); lam = 2 * np.pi * np.arange(1, m + 1) / n
    X = -np.log(4 * np.sin(lam / 2) ** 2); Xc = X - X.mean()
    return (Xc @ np.log(I)) / (Xc @ Xc), np.pi / np.sqrt(6 * Xc @ Xc), m

print("\nGPH estimates of the memory parameter d (m = n^power):")
for c in ["meantemp", "meanpressure"]:
    for lab, x in [("raw", df[c].values), ("deseasonalised", deseas[c].values)]:
        for pw in [0.5, 0.65]:
            d_, se, m = gph(x, pw); print(f"  {c:12s} {lab:14s} m={m:3d}: d={d_:.3f} (s.e. {se:.3f})")
        d_diff = gph(np.diff(x))[0] + 1; print(f"  {c:12s} {lab:14s} via first difference (m=n^0.5): d={d_diff:.3f}")

fig, ax = plt.subplots(2, 2, figsize=(11, 7))
for j, c in enumerate(["meantemp", "meanpressure"]):
    g = fd_curves[c]; a = ax[0, j]; a.plot(g.d, g["KPSS stat"], "o-", color="firebrick", label="KPSS statistic"); a.axhline(.463, ls="--", color="firebrick"); a.axvline(dstar[c], color="grey")
    a2 = a.twinx(); a2.plot(g.d, g["corr with original"], "s-", color="navy"); a2.set_ylabel("correlation with original", color="navy"); a.set_title(f"{c}: d* = {dstar[c]:.2f}"); a.set_xlabel("d"); a.set_ylabel("KPSS (dashed = 5% value)")
    ax[1, j].plot(df.index[-len(frac_diff(df[c].values, dstar[c])[0]):], frac_diff(df[c].values, dstar[c])[0], lw=.7); ax[1, j].set_title(f"{c} after fractional differencing")
plt.suptitle("Figure 2: Stationarity against memory preservation"); plt.tight_layout(); plt.savefig("figs/q2_fig2_fracdiff.png", dpi=150); plt.close()

# ---------------- 3. ACF and Durbin-Levinson PACF
def sample_acf(x, nlags):
    x = np.asarray(x, float) - np.mean(x); c0 = x @ x
    return np.array([x[h:] @ x[:len(x) - h] / c0 for h in range(nlags + 1)])

def durbin_levinson(rho):
    """PACF phi_kk from rho[0..K] (rho[0]=1)."""
    K = len(rho) - 1; out = np.zeros(K + 1); out[0] = 1.0; prev = np.zeros(0)
    for k in range(1, K + 1):
        num = rho[k] - np.dot(prev, rho[k - 1:0:-1]); den = 1 - np.dot(prev, rho[1:k])
        pkk = num / den
        prev = np.r_[prev - pkk * prev[::-1], pkk]; out[k] = pkk
    return out

def bartlett_se(r, n):
    """Bartlett large-lag s.e. of r_h, assuming an MA(h-1): sqrt((1 + 2 sum_{j<h} r_j^2)/n)."""
    return np.sqrt((1 + 2 * np.r_[0, np.cumsum(r[1:-1] ** 2)]) / n)

K = 60
x = df.meantemp.values
r = sample_acf(x, K); ph = durbin_levinson(r)
print("\nDurbin-Levinson vs statsmodels (meantemp, 60 lags): max |ACF diff| %.2e, max |PACF diff| vs 'ldb' %.2e, vs OLS %.4f" % (
    np.abs(r - acf(x, nlags=K, fft=False)).max(), np.abs(ph - pacf(x, nlags=K, method="ldb")).max(), np.abs(ph - pacf(x, nlags=K, method="ols")).max()))

series = {"meantemp level": df.meantemp.values, "meantemp (1-B)": np.diff(df.meantemp.values), "meanpressure level": df.meanpressure.values,
          "meanpressure (1-B)": np.diff(df.meanpressure.values), "meantemp deseasonalised": deseas["meantemp"].values}
fig, ax = plt.subplots(len(series), 2, figsize=(11, 13))
for i, (nm, s) in enumerate(series.items()):
    r = sample_acf(s, K); ph = durbin_levinson(r); n = len(s); se = bartlett_se(r, n); lags = np.arange(1, K + 1)
    ax[i, 0].stem(lags, r[1:], markerfmt=" ", basefmt="k-"); ax[i, 0].fill_between(lags, -1.96 * se, 1.96 * se, alpha=.25); ax[i, 0].set_title(f"ACF: {nm} (Bartlett band)")
    ax[i, 1].stem(lags, ph[1:], markerfmt=" ", basefmt="k-"); ax[i, 1].axhspan(-1.96 / np.sqrt(n), 1.96 / np.sqrt(n), alpha=.25); ax[i, 1].set_title(f"PACF (Durbin-Levinson): {nm}")
    print(f"\n{nm}: ACF lags 1-5 {np.round(r[1:6],3)}  ACF(30)={r[30]:.3f}  PACF lags 1-8 {np.round(ph[1:9],3)}; Bartlett s.e. lag1={se[0]:.3f}, lag60={se[-1]:.3f}")
plt.suptitle("Figure 3: Empirical ACF and PACF", y=1.0); plt.tight_layout(); plt.savefig("figs/q2_fig3_acf_pacf.png", dpi=140); plt.close()

models = {"AR(2): phi=(0.6,0.25)": ([.6, .25], []), "MA(2): theta=(0.7,0.4)": ([], [.7, .4]), "ARMA(1,1): phi=0.7, theta=0.4": ([.7], [.4])}
fig, ax = plt.subplots(3, 2, figsize=(11, 9)); n = 1500
for i, (nm, (p_, q_)) in enumerate(models.items()):
    proc = ArmaProcess(np.r_[1, -np.array(p_)], np.r_[1, np.array(q_)]); th_r = proc.acf(21); th_p = durbin_levinson(th_r)
    sim_x = proc.generate_sample(n, distrvs=rng.standard_normal, burnin=500); s_r = sample_acf(sim_x, 20); s_p = durbin_levinson(s_r); lags = np.arange(1, 21)
    for j, (th, sm, se) in enumerate([(th_r, s_r, bartlett_se(s_r, n)), (th_p, s_p, np.full(20, 1 / np.sqrt(n)))]):
        ax[i, j].bar(lags - .2, th[1:21], .4, label="theoretical"); ax[i, j].bar(lags + .2, sm[1:21], .4, label="sample n=1500"); ax[i, j].fill_between(lags, -1.96 * se, 1.96 * se, alpha=.2, color="grey")
        ax[i, j].set_title(f"{'ACF' if j == 0 else 'PACF'}: {nm}")
    ax[i, 0].legend()
    print(f"\n{nm}\n  theoretical ACF 1-6 {np.round(th_r[1:7],3)}\n  theoretical PACF 1-6 {np.round(th_p[1:7],3)}")
plt.suptitle("Figure 4: Theoretical and simulated ACF/PACF", y=1.0); plt.tight_layout(); plt.savefig("figs/q2_fig4_theory.png", dpi=140); plt.close()

# ---------------- robustness of d* to the KPSS bandwidth (the automatic rule picks 25 lags, which lowers power)
print("\n=== KPSS bandwidth sensitivity (5% critical value 0.463) ===")
rows = []
for c in ["meantemp", "meanpressure"]:
    y = df[c].values
    for bw in [4, int(4 * (len(y) / 100) ** .25), int(12 * (len(y) / 100) ** .25), 25]:
        st0 = kpss(y, nlags=bw)[0]; found = 0.0 if st0 < .463 else None
        if found is None:
            found = next((float(d) for d in np.round(np.arange(0.01, 1.01, 0.01), 2) if kpss(frac_diff(y, d)[0], nlags=bw)[0] < .463), None)
        x = y if found == 0 else frac_diff(y, found)[0]
        rows.append((c, bw, st0, found, np.corrcoef(x, y[-len(x):])[0, 1], len(y) - len(x), adfuller(x, maxlag=25, autolag="AIC")[1]))
bwt = pd.DataFrame(rows, columns=["series", "KPSS lags", "KPSS stat at d=0", "d*", "corr with original", "obs lost", "ADF-AIC p at d*"])
print(bwt.round(4).to_string(index=False)); bwt.round(5).to_csv("q2_bandwidth_sensitivity.csv", index=False)
print("\nSmallest d on a 0.01 grid at which ADF-AIC (max 25 lags) rejects at 5% and stays rejected for the next two steps:")
for c in ["meantemp", "meanpressure"]:
    y = df[c].values; grid_ = np.round(np.arange(0.01, 1.01, 0.01), 2); pv = [adfuller(frac_diff(y, d)[0], maxlag=25, autolag="AIC")[1] for d in grid_]
    idx = next(i for i in range(len(pv) - 2) if max(pv[i:i + 3]) < .05); x = frac_diff(y, grid_[idx])[0]
    print(f"  {c}: d={grid_[idx]:.2f}, p={pv[idx]:.4f}, corr with original={np.corrcoef(x, y[-len(x):])[0,1]:.3f}")
