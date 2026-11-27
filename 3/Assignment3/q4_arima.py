"""Assignment 3, Question 4: Box-Jenkins ARIMA on a Monash repository series.  Run: python q4_arima.py"""
import os, warnings
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats
from statsmodels.tsa.stattools import adfuller, kpss, acf, pacf
from statsmodels.tsa.statespace.sarimax import SARIMAX
from statsmodels.graphics.tsaplots import plot_acf, plot_pacf
from statsmodels.stats.diagnostic import acorr_ljungbox, het_arch
warnings.filterwarnings("ignore")
rng = np.random.default_rng(42)
os.makedirs("figs", exist_ok=True)
SERIES = "T19"

# ---------------- retrieval / subsetting from the .tsf file
lines = open("../data/monash/fred_md_dataset.tsf", encoding="cp1252").read().splitlines()
data = lines[lines.index("@data") + 1:]
rec = next(l for l in data if l.split(":")[0] == SERIES).split(":")
stamp, vals = rec[1], np.array(rec[-1].split(","), float)
y = pd.Series(vals, index=pd.date_range(pd.to_datetime(stamp.split(" ")[0]), periods=len(vals), freq="MS"), name=SERIES)
print(f"Monash FRED-MD, series {SERIES}: {len(y)} monthly values, start stamp '{stamp}', {y.index[0].date()} to {y.index[-1].date()}, missing {y.isna().sum()}")
print(f"first {y.iloc[0]:.0f}, last {y.iloc[-1]:.0f}, min {y.min():.0f}, max {y.max():.0f}")
ly = np.log(y)

# ---------------- 1. identification
print("\n=== 1. Unit-root tests on log series and its differences ===")
for d, s in [(0, ly), (1, ly.diff().dropna()), (2, ly.diff().diff().dropna())]:
    a = adfuller(s, autolag="AIC", regression="ct" if d == 0 else "c"); k_ = kpss(s, regression="ct" if d == 0 else "c", nlags="auto")
    print(f"  d={d}: ADF stat {a[0]:8.3f} p={a[1]:.4g} (lags {a[2]}) | KPSS stat {k_[0]:.3f} p={k_[1]:.3f} (lags {k_[2]}) | sd {s.std():.5f}")
d = 0; s = ly.copy()
while d < 2 and kpss(s, regression="c", nlags="auto")[1] < .05:
    d += 1; s = s.diff().dropna()
D = d
print("Differencing order chosen by repeated KPSS (level, 5%):", D)
w = ly.copy()
for _ in range(D):
    w = w.diff()
w = w.dropna()
print("mean of differenced series %.6f, s.e. (naive) %.6f" % (w.mean(), w.std() / np.sqrt(len(w))))
print("ACF lags 1-12 :", np.round(acf(w, nlags=12)[1:], 3)); print("PACF lags 1-12:", np.round(pacf(w, nlags=12, method="ywm")[1:], 3))
fig, ax = plt.subplots(2, 2, figsize=(11, 7))
ax[0, 0].plot(ly); ax[0, 0].set_title(f"log {SERIES}"); ax[0, 1].plot(w); ax[0, 1].set_title(f"log {SERIES}, differenced d={D}")
plot_acf(w, lags=48, ax=ax[1, 0], title="ACF of differenced series"); plot_pacf(w, lags=48, ax=ax[1, 1], title="PACF of differenced series", method="ywm")
plt.suptitle("Figure 1: Identification"); plt.tight_layout(); plt.savefig("figs/q4_fig1_ident.png", dpi=150); plt.close()

CONST = "c" if D <= 1 else "n"
def fit(series, p, q, d=D, const=True):
    # for d=1 a constant on the differenced scale is a drift; fit on the differenced data so that it is identified
    z = np.diff(np.log(series), n=d) * 100       # in percent, for numerical stability
    return SARIMAX(z, order=(p, 0, q), trend="c" if const else "n").fit(disp=False, maxiter=500)

def crit(res):
    n, k = res.nobs, len(res.params)
    return res.aic, res.aic + 2 * k * (k + 1) / (n - k - 1), res.bic

cache = {}
def get(p, q, c):
    if (p, q, c) not in cache:
        r = fit(y.values, p, q, const=c); cache[(p, q, c)] = (r, *crit(r), bool(r.mle_retvals.get("converged", True)))
    return cache[(p, q, c)]

grid = pd.DataFrame([(p, q, c, *get(p, q, c)[1:]) for p in range(0, 6) for q in range(0, 6) for c in (True, False)], columns=["p", "q", "drift", "AIC", "AICc", "BIC", "converged"])
grid.to_csv("q4_grid.csv", index=False)
good = grid[grid.converged]
print(f"\nFull grid p,q=0..5, with/without drift: {len(grid)} models, {len(good)} converged")
for cr in ["AIC", "AICc", "BIC"]:
    print(f"  Top 5 by {cr}:"); print(good.nsmallest(5, cr)[["p", "q", "drift", "AIC", "AICc", "BIC"]].round(2).to_string(index=False))

def stepwise():
    """Hyndman-Khandakar style stepwise search minimising AICc."""
    start = [(2, 2, True), (0, 0, True), (1, 0, True), (0, 1, True)]
    best = min(start, key=lambda m: get(*m)[2]); path = [best]; seen = set(start)
    while True:
        p, q, c = best
        moves = [(p + a, q + b, c) for a, b in [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1)]] + [(p, q, not c)]
        moves = [m for m in moves if 0 <= m[0] <= 5 and 0 <= m[1] <= 5]
        seen.update(moves); cand = min(moves, key=lambda m: get(*m)[2])
        if get(*cand)[2] < get(*best)[2] - 1e-6: best = cand; path.append(best)
        else: return best, path, len(seen)
sw, path, nfit = stepwise()
print(f"\nStepwise search: path {path} -> best ARIMA({sw[0]},{D},{sw[1]}) drift={sw[2]} after {nfit} fits (AICc {get(*sw)[2]:.2f})")

pen = lambda nn, k: 2 * k + 2 * k * (k + 1) / (nn - k - 1)
print("Cost of going from k=8 to k=9 parameters: n=%d: AIC 2.00, AICc %.3f, BIC %.2f | n=60: AIC 2.00, AICc %.2f, BIC %.2f" % (
    len(w), pen(len(w), 9) - pen(len(w), 8), np.log(len(w)), pen(60, 9) - pen(60, 8), np.log(60)))

def root_screen(p, q, c):
    """Reject fits with (near) cancelling AR and MA factors or an AR root on the unit circle."""
    r = get(p, q, c)[0]
    ar_r = np.roots(np.r_[-r.arparams[::-1], 1]) if p else np.array([]); ma_r = np.roots(np.r_[r.maparams[::-1], 1]) if q else np.array([])
    gap = min((abs(a - b) for a in ar_r for b in ma_r), default=np.inf)
    return gap > 0.10 and (not p or np.abs(ar_r).min() > 1.01), gap

screen = [root_screen(int(a), int(b), bool(k)) for a, b, k in good[["p", "q", "drift"]].values]
good = good.assign(admissible=[a for a, _ in screen], root_gap=[b for _, b in screen])
print("\nRoot screen (reject AR-MA root distance <= 0.10 or AR root modulus <= 1.01):")
print(good.nsmallest(8, "AICc")[["p", "q", "drift", "AICc", "BIC", "root_gap", "admissible"]].round(3).to_string(index=False))
unscreened_best = good.nsmallest(1, "AICc").iloc[0]
ug = get(int(unscreened_best.p), int(unscreened_best.q), bool(unscreened_best.drift))[0]
print(f"Rejected minimum-AICc model ARIMA({int(unscreened_best.p)},{D},{int(unscreened_best.q)}): AR root moduli {np.round(np.abs(np.roots(np.r_[-ug.arparams[::-1], 1])),3)}, MA root moduli {np.round(np.abs(np.roots(np.r_[ug.maparams[::-1], 1])),3)}, root gap {unscreened_best.root_gap:.3f}")
good_all, good = good, good[good.admissible]

# top two candidates: best by AICc and best by BIC (next best AICc if they coincide)
c1 = tuple(good.nsmallest(1, "AICc")[["p", "q", "drift"]].iloc[0]); c2 = tuple(good.nsmallest(1, "BIC")[["p", "q", "drift"]].iloc[0])
if c1 == c2: c2 = tuple(good.nsmallest(2, "AICc")[["p", "q", "drift"]].iloc[1])
cands = [(int(a), int(b), bool(c)) for a, b, c in (c1, c2)]
label = lambda m: f"ARIMA({m[0]},{D},{m[1]}){' + drift' if m[2] else ''}"
print("\nTop two candidates:", [label(m) for m in cands])

# ---------------- 2. diagnostics on standardised innovations
print("\n=== 2. Diagnostics ===")
diag = []
for i, m in enumerate(cands):
    res = get(*m)[0]; p, q, c = m
    z = res.filter_results.standardized_forecasts_error[0][max(p, q, 1):]
    print(f"\n--- {label(m)}  (series in 100*log differences)")
    tab = pd.DataFrame({"estimate": res.params, "std error": res.bse, "t ratio": res.params / res.bse, "p": res.pvalues}, index=res.param_names)
    print(tab.round(4).to_string()); tab.to_csv(f"q4_params_model{i+1}.csv")
    ar_r = np.roots(np.r_[-res.arparams[::-1], 1]) if p else []; ma_r = np.roots(np.r_[res.maparams[::-1], 1]) if q else []
    print("  AR root moduli:", np.round(np.sort(np.abs(ar_r)), 3), " MA root moduli:", np.round(np.sort(np.abs(ma_r)), 3))
    if p and q: print("  closest AR-MA root distance: %.3f" % min(abs(a - b) for a in ar_r for b in ma_r))
    for mlag in [12, 24, 36]:
        lb = acorr_ljungbox(z, lags=[mlag], model_df=p + q); lb2 = acorr_ljungbox(z ** 2, lags=[mlag]); arch = het_arch(z, nlags=mlag)
        print(f"  m={mlag}: Ljung-Box Q={lb.lb_stat.iloc[0]:.2f} (df {mlag-p-q}) p={lb.lb_pvalue.iloc[0]:.4g} | LB on z^2 Q={lb2.lb_stat.iloc[0]:.2f} p={lb2.lb_pvalue.iloc[0]:.4g} | ARCH-LM={arch[0]:.2f} p={arch[1]:.4g}")
        diag.append((label(m), mlag, lb.lb_stat.iloc[0], lb.lb_pvalue.iloc[0], lb2.lb_stat.iloc[0], lb2.lb_pvalue.iloc[0], arch[0], arch[1]))
    jb = stats.jarque_bera(z); sh = stats.shapiro(z)
    print(f"  Jarque-Bera={jb[0]:.1f} p={jb[1]:.3g}; Shapiro-Wilk W={sh[0]:.4f} p={sh[1]:.3g}; skew={stats.skew(z):.3f}; excess kurtosis={stats.kurtosis(z):.3f}")
    print(f"  |z|>3: {(np.abs(z) > 3).sum()} of {len(z)} (normal expectation {0.0027*len(z):.1f}); largest |z| = {np.abs(z).max():.2f} on {w.index[max(p, q, 1) + np.abs(z).argmax()].date()}")
    a_ = acf(z, nlags=48); big = [k for k in range(1, 49) if abs(a_[k]) > 1.96 / np.sqrt(len(z))]
    print("  residual ACF lags outside 95% band:", {k: round(a_[k], 3) for k in big})
    half = len(z) // 2; print(f"  residual sd first half {z[:half].std():.3f}, second half {z[half:].std():.3f}")
    fig, ax = plt.subplots(2, 3, figsize=(14, 7))
    zi = pd.Series(z, index=w.index[max(p, q, 1):])
    ax[0, 0].plot(zi, lw=.7); ax[0, 0].set_title("standardised innovations"); plot_acf(z, lags=36, ax=ax[0, 1], title="ACF of z"); plot_acf(z ** 2, lags=36, ax=ax[0, 2], title="ACF of z^2")
    ax[1, 0].hist(z, bins=40, density=True); xx = np.linspace(-5, 5, 200); ax[1, 0].plot(xx, stats.norm.pdf(xx)); ax[1, 0].set_title("histogram vs N(0,1)")
    stats.probplot(z, plot=ax[1, 1]); ax[1, 1].set_title("normal Q-Q"); ax[1, 2].plot(zi.rolling(36).std()); ax[1, 2].set_title("36-month rolling sd of z")
    plt.suptitle(f"Figure {i+2}: Diagnostics, {label(m)}"); plt.tight_layout(); plt.savefig(f"figs/q4_fig{i+2}_diag.png", dpi=140); plt.close()
pd.DataFrame(diag, columns=["model", "m", "LB Q", "LB p", "LB z2 Q", "LB z2 p", "ARCH LM", "ARCH p"]).to_csv("q4_diagnostics.csv", index=False)

# ---------------- 3. forecasting with psi weights
BEST = cands[0]; p, q, c = BEST; H = 24
def psi_weights(ar, ma, d, H):
    """psi(B) = theta(B) / [phi(B)(1-B)^d], first H coefficients."""
    full_ar = np.r_[1.0, -np.asarray(ar)]
    for _ in range(d): full_ar = np.convolve(full_ar, [1.0, -1.0])
    psi = np.zeros(H); psi[0] = 1
    for j in range(1, H):
        v = ma[j - 1] if j - 1 < len(ma) else 0.0
        for i in range(1, min(j, len(full_ar) - 1) + 1): v -= full_ar[i] * psi[j - i]
        psi[j] = v
    return psi

def unpack(par, p, q, c):
    par = np.asarray(par); i = int(c)
    return (par[0] if c else 0.0), par[i:i + p], par[i + p:i + p + q], par[-1]

def innovations(z, const, ar, ma):
    p, q = len(ar), len(ma); mu = const / (1 - np.sum(ar)); x = z - mu; e = np.zeros(len(z))
    for t in range(len(z)):
        v = x[t]
        for i in range(p):
            if t - i - 1 >= 0: v -= ar[i] * x[t - i - 1]
        for j in range(q):
            if t - j - 1 >= 0: v -= ma[j] * e[t - j - 1]
        e[t] = v
    return mu, x, e

def simulate_paths(res, z, p, q, c, H, nsim=2000):
    """Predictive simulation: parameters drawn from their asymptotic normal distribution (estimation uncertainty),
    future shocks resampled from the centred empirical residuals (no normality assumption)."""
    cov = res.cov_params(); paths = np.empty((nsim, H)); k = 0; tries = 0
    pool = innovations(z, *unpack(res.params, p, q, c)[:3])[2][max(p, q, 1):]; pool = pool - pool.mean()
    while k < nsim and tries < nsim * 5:
        tries += 1
        par = rng.multivariate_normal(res.params, cov, check_valid="ignore"); const, ar, ma, _ = unpack(par, p, q, c)
        if p and np.any(np.abs(np.roots(np.r_[-ar[::-1], 1])) <= 1.001): continue
        if q and np.any(np.abs(np.roots(np.r_[ma[::-1], 1])) <= 1.001): continue
        mu, x, e = innovations(z, const, ar, ma)
        xx = list(x[-max(p, 1):]); ee = list(e[-max(q, 1):]); shocks = rng.choice(pool, H)
        for h in range(H):
            v = shocks[h] + sum(ar[i] * xx[-i - 1] for i in range(p)) + sum(ma[j] * ee[-j - 1] for j in range(q))
            xx.append(v); ee.append(shocks[h]); paths[k, h] = v + mu
        k += 1
    return paths[:k]

res = get(*BEST)[0]; const, ar, ma, s2 = unpack(res.params, p, q, c)
psi = psi_weights(ar, ma, D, H)
print(f"\n=== 3. Forecasting with {label(BEST)} ===")
print("psi weights 0-11:", np.round(psi[:12], 4)); print("psi weight at h=24: %.4f" % psi[-1])
z_all = np.diff(ly.values, n=D) * 100
mean_w = res.forecast(H)                              # forecasts of the differenced (percent) series
def integrate(wpct, hist_log, d=D):
    """Undo d differences: wpct are future values of 100 * diff^d(log y), along the last axis."""
    path = np.asarray(wpct) / 100
    for k in range(d - 1, -1, -1):
        path = np.diff(hist_log, n=k)[-1] + np.cumsum(path, axis=-1)
    return path

point_log = integrate(mean_w, ly.values)
se = np.sqrt(s2 * np.cumsum(psi ** 2)) / 100
sim_log = integrate(simulate_paths(res, z_all, p, q, c, H, 5000), ly.values)
idx = pd.date_range(y.index[-1] + pd.offsets.MonthBegin(1), periods=H, freq="MS")
fc = pd.DataFrame({"point": np.exp(point_log)}, index=idx)
for lvl, zc in [(80, 1.2816), (95, 1.96)]:
    fc[f"lo{lvl} psi"] = np.exp(point_log - zc * se); fc[f"hi{lvl} psi"] = np.exp(point_log + zc * se)
    fc[f"lo{lvl} sim"] = np.exp(np.quantile(sim_log, (1 - lvl / 100) / 2, axis=0)); fc[f"hi{lvl} sim"] = np.exp(np.quantile(sim_log, 1 - (1 - lvl / 100) / 2, axis=0))
fc.to_csv("q4_forecast.csv"); print(fc.iloc[[0, 2, 5, 11, 17, 23]].round(0).T.to_string())
print("s.e. (log scale) psi-weight vs simulation at h=1, 12, 24:", np.round(se[[0, 11, 23]], 5), np.round(sim_log.std(axis=0)[[0, 11, 23]], 5))
fig, ax = plt.subplots(figsize=(11, 4.8)); ax.plot(y.iloc[-120:], color="k", label="observed"); ax.plot(fc.point, color="crimson", label="forecast")
ax.fill_between(idx, fc["lo95 sim"], fc["hi95 sim"], alpha=.18, color="crimson", label="95% (simulation)"); ax.fill_between(idx, fc["lo80 sim"], fc["hi80 sim"], alpha=.3, color="crimson", label="80% (simulation)")
ax.plot(fc["lo95 psi"], "k:", lw=1, label="95% (psi, Gaussian)"); ax.plot(fc["hi95 psi"], "k:", lw=1); ax.legend(); ax.set_title(f"Figure 4: 24-month forecast, {label(BEST)}")
plt.tight_layout(); plt.savefig("figs/q4_fig4_forecast.png", dpi=150); plt.close()

# rolling coverage
print("\n--- Rolling-window coverage (orders held fixed, parameters re-estimated at each origin) ---")
origins = list(range(len(y) - 300, len(y) - H + 1, 6))
hit = {(m, k): [] for m in ["psi Gaussian", "simulation"] for k in (80, 95)}; width = {k_: [] for k_ in hit}; odates = []
for o in origins:
    train = y.values[:o]; r_ = fit(train, p, q, const=c); co, a_, m_, s2_ = unpack(r_.params, p, q, c)
    ps = psi_weights(a_, m_, D, H); pt = integrate(r_.forecast(H), np.log(train)); se_ = np.sqrt(s2_ * np.cumsum(ps ** 2)) / 100
    sims = integrate(simulate_paths(r_, np.diff(np.log(train), n=D) * 100, p, q, c, H, 600), np.log(train))
    actual = np.log(y.values[o:o + H]); odates.append(y.index[o])
    for lvl, zc in [(80, 1.2816), (95, 1.96)]:
        for meth, lo, hi in [("psi Gaussian", pt - zc * se_, pt + zc * se_), ("simulation", np.quantile(sims, (1 - lvl / 100) / 2, axis=0), np.quantile(sims, 1 - (1 - lvl / 100) / 2, axis=0))]:
            hit[(meth, lvl)].append((actual >= lo) & (actual <= hi)); width[(meth, lvl)].append(hi - lo)
print(f"{len(origins)} origins, {odates[0].date()} to {odates[-1].date()}, every 6 months, horizons 1-{H}")
rows = []
for (meth, lvl), v in hit.items():
    A = np.array(v)
    for h in [1, 3, 6, 12, 24]:
        rows.append((meth, lvl, str(h), A[:, h - 1].mean(), np.mean(width[(meth, lvl)], axis=0)[h - 1], A.shape[0]))
    rows.append((meth, lvl, "all 1-24", A.mean(), np.mean(width[(meth, lvl)]), A.size))
cov = pd.DataFrame(rows, columns=["method", "nominal", "horizon", "coverage", "mean width (log)", "n"]); cov.to_csv("q4_coverage.csv", index=False)
print(cov.round(4).to_string(index=False))
print("Binomial s.e. with %d independent origins: 80%% level %.3f, 95%% level %.3f" % (len(origins), np.sqrt(.8 * .2 / len(origins)), np.sqrt(.95 * .05 / len(origins))))
print("\nCoverage (psi Gaussian, all horizons) by sub-period:")
od = pd.DatetimeIndex(odates)
for lo_, hi_ in [(od[0].year, 2000), (2001, 2007), (2008, 2010), (2011, od[-1].year)]:
    mask = (od.year >= lo_) & (od.year <= hi_)
    if mask.sum(): print(f"  origins {lo_}-{hi_} (n={mask.sum()}): 80% -> {np.array(hit[('psi Gaussian',80)])[mask].mean():.3f}, 95% -> {np.array(hit[('psi Gaussian',95)])[mask].mean():.3f}")
fig, ax = plt.subplots(1, 2, figsize=(11, 4))
for a, lvl in zip(ax, (80, 95)):
    for meth in ["psi Gaussian", "simulation"]:
        a.plot(range(1, H + 1), np.array(hit[(meth, lvl)]).mean(axis=0), "o-", ms=3, label=meth)
    a.axhline(lvl / 100, color="k", ls="--"); a.set_ylim(.4, 1.02); a.set_title(f"nominal {lvl}%"); a.set_xlabel("horizon"); a.legend()
plt.suptitle("Figure 5: Empirical coverage by horizon"); plt.tight_layout(); plt.savefig("figs/q4_fig5_coverage.png", dpi=150); plt.close()

# ---------------- sensitivity: is d=2 over-differencing?  Compare with the best d=1 specification
print("\n=== Sensitivity to the differencing order ===")
w1 = ly.diff().dropna()
print("d=1 ACF lags 1,2,3,6,12,24:", np.round(acf(w1, nlags=24)[[1, 2, 3, 6, 12, 24]], 3))
print("d=2 lag-1 autocorrelation: %.3f (values below -0.5 are a warning sign of over-differencing)" % acf(ly.diff().diff().dropna(), nlags=1)[1])
d1 = []
for p1 in range(0, 6):
    for q1 in range(0, 6):
        r1 = fit(y.values, p1, q1, d=1, const=True)
        if not r1.mle_retvals.get("converged", True): continue
        ar_r = np.roots(np.r_[-r1.arparams[::-1], 1]) if p1 else np.array([]); ma_r = np.roots(np.r_[r1.maparams[::-1], 1]) if q1 else np.array([])
        gap = min((abs(a - b) for a in ar_r for b in ma_r), default=np.inf)
        if gap > 0.10 and (not p1 or np.abs(ar_r).min() > 1.01): d1.append((crit(r1)[1], p1, q1, r1))
d1.sort(key=lambda t_: t_[0]); _, p1, q1, r1 = d1[0]
z1 = r1.filter_results.standardized_forecasts_error[0][max(p1, q1, 1):]
print(f"Best admissible d=1 model by AICc: ARIMA({p1},1,{q1}) + drift (information criteria are not comparable across different d)")
print("  AR root moduli", np.round(np.sort(np.abs(np.roots(np.r_[-r1.arparams[::-1], 1]))), 3) if p1 else "-")
for mlag in [12, 24, 36]:
    print("  Ljung-Box m=%d p=%.4g" % (mlag, acorr_ljungbox(z1, lags=[mlag], model_df=p1 + q1).lb_pvalue.iloc[0]))
print("Rolling comparison on the same origins (RMSE of log forecasts; Gaussian psi-weight interval coverage):")
comp = []
for lab, (pp, qq, cc, dd) in {label(BEST): (p, q, c, D), f"ARIMA({p1},1,{q1}) + drift": (p1, q1, True, 1)}.items():
    err, h80, h95, wid = [], [], [], []
    for o in origins:
        train = y.values[:o]; r_ = fit(train, pp, qq, d=dd, const=cc); _, a_, m_, s2_ = unpack(r_.params, pp, qq, cc)
        pt = integrate(r_.forecast(H), np.log(train), d=dd); se_ = np.sqrt(s2_ * np.cumsum(psi_weights(a_, m_, dd, H) ** 2)) / 100
        act = np.log(y.values[o:o + H]); err.append(act - pt); wid.append(2 * 1.96 * se_)
        h80.append(np.abs(act - pt) <= 1.2816 * se_); h95.append(np.abs(act - pt) <= 1.96 * se_)
    E = np.array(err)
    for h in [1, 6, 12, 24]:
        comp.append((lab, h, np.sqrt(np.mean(E[:, h - 1] ** 2)), np.array(h80)[:, h - 1].mean(), np.array(h95)[:, h - 1].mean(), np.mean(wid, axis=0)[h - 1]))
comp = pd.DataFrame(comp, columns=["model", "h", "RMSE(log)", "cover 80", "cover 95", "95% width (log)"]); comp.to_csv("q4_d_sensitivity.csv", index=False)
print(comp.round(4).to_string(index=False))
