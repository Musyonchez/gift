"""Assignment 3, Question 3: ETS and ARMA methods on a Kenyan county food-price series.  Run: python q3_foodprices.py"""
import os, warnings
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats, linalg
from scipy.optimize import minimize
from statsmodels.tsa.stattools import adfuller, kpss
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.arima.estimators.hannan_rissanen import hannan_rissanen as sm_hr
from statsmodels.graphics.tsaplots import plot_acf, plot_pacf
from statsmodels.stats.diagnostic import acorr_ljungbox
warnings.filterwarnings("ignore")
np.random.seed(42)
os.makedirs("figs", exist_ok=True)
COUNTY, SUB = "Kitui", "Kitui Central"
M = 12

# ---------------- data filtering
j = pd.read_csv("../data/jfsm/KEN_JMR_data.csv", low_memory=False)
j["date"] = pd.to_datetime(dict(year=j.year, month=j.month, day=1))
full = j[(j.adm1_name == COUNTY) & (j.adm2_name == SUB)].set_index("date")["food_prices_original"].sort_index().asfreq("MS")
print(f"Unit: {SUB}, {COUNTY} county. Series: food_prices_original. {full.index[0].date()} to {full.index[-1].date()}, n={len(full)}, missing={full.isna().sum()}")
print("\nAnomaly check, monthly values 2022-10 to 2024-08:"); print(full.loc["2022-10":"2024-08"].round(3).to_string())
allk = j.pivot_table(index="date", columns="adm2_pcode", values="food_prices_original")
ratio = allk.loc["2024-01-01"] / allk.loc["2022-12-01"]
print("Jan-2024 / Dec-2022 ratio across all %d sub-counties: median %.2f, min %.2f, max %.2f" % (ratio.notna().sum(), ratio.median(), ratio.min(), ratio.max()))
y = full.loc[:"2022-12-01"]
print(f"Analysis window: {y.index[0].date()} to {y.index[-1].date()} (n={len(y)}); min {y.min():.3f} max {y.max():.3f}")
fig, ax = plt.subplots(2, 1, figsize=(11, 6))
ax[0].plot(full); ax[0].axvspan(pd.Timestamp("2023-01-01"), full.index[-1], color="red", alpha=.08); ax[0].set_title("Figure 1a: Full series (shaded part excluded)")
ax[1].plot(y); ax[1].set_title("Figure 1b: Analysis window 2009-2022"); plt.tight_layout(); plt.savefig("figs/q3_fig1_series.png", dpi=150); plt.close()

# ---------------- 1. exponential smoothing, innovations state-space form
def decomp_init(v, m=M, years=3):
    """Initial level, slope and seasonal states from a classical decomposition of the first `years` years."""
    s = pd.Series(v[:years * m]); trend = s.rolling(m, center=True).mean().rolling(2).mean().shift(-1)
    ok = trend.notna().values; t = np.arange(len(s))
    slope, icept = np.polyfit(t[ok], trend[ok], 1)
    out = {"l": icept - slope, "b": slope}
    for kind in ("add", "mul"):
        d = (s - trend) if kind == "add" else s / trend
        idx = d[ok].groupby(t[ok] % m).mean().reindex(range(m)).values
        out[kind] = idx - idx.mean() if kind == "add" else idx / idx.mean()
    return out

SPEC = {"SES  ETS(A,N,N)": (False, False, None), "Holt  ETS(A,A,N)": (True, False, None), "Damped  ETS(A,Ad,N)": (True, True, None),
        "HW additive  ETS(A,A,A)": (True, False, "add"), "HW multiplicative  ETS(M,A,M)": (True, False, "mul")}

def ets_filter(v, par, spec, init, m=M):
    """One pass of the innovations state-space recursion. Returns one-step means, innovations and final states."""
    trend, damped, seas = spec; alpha = par[0]; i = 1
    beta = par[i] if trend else 0.0; i += trend
    gamma = par[i] if seas else 0.0; i += bool(seas)
    phi = par[i] if damped else 1.0
    l = init["l"] if trend else v[:m].mean(); b = init["b"] if trend else 0.0
    s = list(init[seas]) if seas else None
    mu, e = np.empty(len(v)), np.empty(len(v))
    for t in range(len(v)):
        base = l + phi * b
        if seas == "mul":
            st = s[t % m]; mu[t] = base * st; e[t] = (v[t] - mu[t]) / mu[t]
            l, b, s[t % m] = base * (1 + alpha * e[t]), phi * b + beta * base * e[t], st * (1 + gamma * e[t])
        else:
            st = s[t % m] if seas else 0.0; mu[t] = base + st; e[t] = v[t] - mu[t]
            l, b = base + alpha * e[t], phi * b + beta * e[t]
            if seas: s[t % m] = st + gamma * e[t]
    return mu, e, (l, b, s, phi)

def concentrated_nll(par, v, spec, init):
    """-2 log L with sigma^2 concentrated out (constants dropped): n log(sum e^2) + 2 sum log|mu| (last term: multiplicative errors only)."""
    mu, e, _ = ets_filter(v, par, spec, init)
    if not np.all(np.isfinite(e)) or (spec[2] == "mul" and np.any(mu <= 0)): return 1e12
    val = len(v) * np.log(np.sum(e ** 2))
    return val + (2 * np.sum(np.log(np.abs(mu))) if spec[2] == "mul" else 0)

def ets_fit(v, spec, starts=3):
    trend, damped, seas = spec; init = decomp_init(v)
    bounds = [(1e-4, 0.9999)] + ([(1e-4, 0.9999)] if trend else []) + ([(1e-4, 0.9999)] if seas else []) + ([(0.80, 0.98)] if damped else [])
    best = None
    for a0, b0, g0 in [(.9, .1, .05), (.5, .05, .1), (.99, .3, .01)][:starts]:
        x0 = [a0] + ([b0] if trend else []) + ([g0] if seas else []) + ([0.9] if damped else [])
        # usual admissibility region: beta <= alpha, gamma <= 1 - alpha
        def obj(p):
            a = p[0]; pen = 0.0
            if trend and p[1] > a: pen += 1e6 * (p[1] - a)
            if seas and p[1 + trend] > 1 - a: pen += 1e6 * (p[1 + trend] - (1 - a))
            return concentrated_nll(p, v, spec, init) + pen
        r = minimize(obj, x0, bounds=bounds, method="L-BFGS-B")
        if best is None or r.fun < best.fun: best = r
    return best.x, init, best.fun

def ets_forecast(v, par, spec, init, h):
    _, _, (l, b, s, phi) = ets_filter(v, par, spec, init); n = len(v); out = []
    for k in range(1, h + 1):
        damp = sum(phi ** i for i in range(1, k + 1)); base = l + damp * b
        if spec[2] == "add": base += s[(n + k - 1) % M]
        if spec[2] == "mul": base *= s[(n + k - 1) % M]
        out.append(base)
    return np.array(out)

v = y.values
print("\n=== 1. ETS fits on 2009-2022 (parameters minimise the concentrated Gaussian likelihood) ===")
rows = []
for name, spec in SPEC.items():
    par, init, nll = ets_fit(v, spec); mu, e, _ = ets_filter(v, par, spec, init)
    names = ["alpha"] + (["beta"] if spec[0] else []) + (["gamma"] if spec[2] else []) + (["phi"] if spec[1] else [])
    k = len(par) + 1
    row = {"model": name, **dict(zip(names, par)), "-2logL*": nll, "AICc*": nll + 2 * k + 2 * k * (k + 1) / (len(v) - k - 1),
           "1-step RMSE": np.sqrt(np.mean((v - mu) ** 2)), "LB(12) p": acorr_ljungbox(e, lags=[12])["lb_pvalue"].iloc[0]}
    sse = minimize(lambda p: np.sum((v - ets_filter(v, p, spec, init)[0]) ** 2), par, bounds=[(1e-4, .9999)] * (len(par) - spec[1]) + ([(.8, .98)] if spec[1] else []), method="L-BFGS-B")
    row["alpha (min SSE)"] = sse.x[0]
    rows.append(row)
et = pd.DataFrame(rows); print(et.round(4).to_string(index=False)); et.round(5).to_csv("q3_ets_parameters.csv", index=False)
init = decomp_init(v)
print("\nInitial states from decomposition of first 36 months: l0=%.4f b0=%.5f" % (init["l"], init["b"]))
print("  additive seasonal :", np.round(init["add"], 4)); print("  multiplicative    :", np.round(init["mul"], 4))

# ---------------- 2. ARMA on the stationary transform
x = np.log(y).diff().dropna(); X = x.values; n = len(X)
print("\n=== 2. Stationarity ===")
for nm, s in [("log price", np.log(y)), ("diff log price", x)]:
    a = adfuller(s, autolag="AIC"); k_ = kpss(s, nlags="auto")
    print(f"  {nm:15s} ADF stat {a[0]:.3f} p={a[1]:.4g} | KPSS stat {k_[0]:.3f} p={k_[1]:.3f}")
print("  mean of X: %.5f, sd %.5f, lag-1 autocorrelation %.3f" % (X.mean(), X.std(), x.autocorr(1)))
fig, ax = plt.subplots(1, 3, figsize=(13, 3.6)); ax[0].plot(x); ax[0].set_title("Figure 2: X_t = diff log price")
plot_acf(x, lags=36, ax=ax[1], title="ACF of X_t"); plot_pacf(x, lags=36, ax=ax[2], title="PACF of X_t", method="ywm")
plt.tight_layout(); plt.savefig("figs/q3_fig2_acf.png", dpi=150); plt.close()
Xc = X - X.mean()

def yule_walker(z, p):
    n = len(z); g = np.array([z[h:] @ z[:n - h] / n for h in range(p + 1)])
    phi = linalg.solve_toeplitz(g[:p], g[1:p + 1]); return phi, g[0] - phi @ g[1:p + 1]

def cls_ar(z, p):
    A = np.column_stack([z[p - i:len(z) - i] for i in range(1, p + 1)]); b = np.linalg.lstsq(A, z[p:], rcond=None)[0]
    e = z[p:] - A @ b; return b, e @ e / len(e)

def poly_roots(coefs, sign):
    """Roots of 1 + sign*(c1 z + ... + ck z^k). sign=-1 for AR phi(z), +1 for MA theta(z)."""
    if len(coefs) == 0: return np.array([])
    return np.roots(np.r_[sign * np.asarray(coefs)[::-1], 1.0])

def fmt_mod(r): return "-" if len(r) == 0 else ", ".join(f"{m:.3f}" for m in np.sort(np.abs(r)))

print("\n--- AR(p): Yule-Walker vs conditional least squares ---")
ar_rows = []
for p in [1, 2, 3, 4]:
    for meth, fn in [("Yule-Walker", yule_walker), ("CLS", cls_ar)]:
        phi, s2 = fn(Xc, p); r = poly_roots(phi, -1)
        ar_rows.append((p, meth, ", ".join(f"{c:.4f}" for c in phi), s2, fmt_mod(r), bool(np.all(np.abs(r) > 1))))
art = pd.DataFrame(ar_rows, columns=["p", "method", "phi", "sigma2", "root moduli", "stationary"]); print(art.to_string(index=False)); art.to_csv("q3_ar_estimates.csv", index=False)

def arma_exact_loglik(params, z, p, q):
    """Exact Gaussian log-likelihood by the Kalman filter (Harvey state-space form), sigma^2 concentrated out."""
    phi, th = params[:p], params[p:p + q]; r = max(p, q + 1)
    T = np.zeros((r, r)); T[:p, 0] = phi; T[:-1, 1:] = np.eye(r - 1); R = np.r_[1.0, th, np.zeros(r - 1 - q)]
    if p and np.any(np.abs(poly_roots(phi, -1)) <= 1.0001): return -1e10
    P = np.linalg.solve(np.eye(r * r) - np.kron(T, T), np.outer(R, R).ravel()).reshape(r, r)   # stationary initial variance
    a = np.zeros(r); ssq = 0.0; logF = 0.0
    for zt in z:
        F = P[0, 0]; v_ = zt - a[0]; K = P[:, 0] / F
        ssq += v_ * v_ / F; logF += np.log(F)
        a_f = a + K * v_; P_f = P - np.outer(K, P[0, :])
        a = T @ a_f; P = T @ P_f @ T.T + np.outer(R, R)
    n = len(z); s2 = ssq / n
    return -0.5 * (n * np.log(2 * np.pi * s2) + logF + n)

def hannan_rissanen(z, p, q, m=None):
    """Stage 1: long AR(m) -> innovations. Stage 2: OLS on lags of z and innovations. Stage 3: bias correction."""
    n = len(z); m = m or max(int(np.ceil(10 * np.log10(n))), max(p, q) + 5)
    a_long, _ = yule_walker(z, m); eps = np.zeros(n)
    for t in range(m, n): eps[t] = z[t] - a_long @ z[t - m:t][::-1]
    s = m + max(p, q)
    A = np.column_stack([z[s - i:n - i] for i in range(1, p + 1)] + [eps[s - j:n - j] for j in range(1, q + 1)])
    b2 = np.linalg.lstsq(A, z[s:], rcond=None)[0]; phi, th = b2[:p], b2[p:]
    # stage 3 (Hannan & Rissanen 1982; Gomez-Maravall): filter the stage-2 residuals and regress to obtain a correction
    et_, ar_f, ma_f = np.zeros(n), np.zeros(n), np.zeros(n)
    for t in range(max(p, q), n):
        et_[t] = z[t] - phi @ z[t - p:t][::-1] if p else z[t]
        if q: et_[t] -= th @ et_[t - q:t][::-1]
    for t in range(max(p, q), n):
        ar_f[t] = et_[t] + (phi @ ar_f[t - p:t][::-1] if p else 0)
        ma_f[t] = et_[t] - (th @ ma_f[t - q:t][::-1] if q else 0)
    s3 = max(p, q) * 2
    B = np.column_stack([ar_f[s3 - i:n - i] for i in range(1, p + 1)] + [ma_f[s3 - j:n - j] for j in range(1, q + 1)])
    corr = np.linalg.lstsq(B, et_[s3:], rcond=None)[0]
    ok = np.all(np.abs(poly_roots(th, 1)) > 1) if q else True
    return b2, (b2 + corr if ok else b2), m

def my_emle(z, p, q, start):
    start = np.asarray(start, float).copy()
    if arma_exact_loglik(start, z, p, q) < -1e9: start = np.zeros(p + q)
    def obj(par):
        if q and np.any(np.abs(poly_roots(par[p:], 1)) <= 1.0001): return 1e10
        return -arma_exact_loglik(par, z, p, q)
    best = min((minimize(obj, s0, method="Nelder-Mead", options={"maxiter": 6000, "xatol": 1e-7, "fatol": 1e-9}) for s0 in [start, np.zeros(p + q)]), key=lambda r: r.fun)
    return best.x, -best.fun

print("\n--- MA(q) and ARMA(p,q): exact MLE (own Kalman filter, statsmodels check) vs Hannan-Rissanen ---")
cands = [(0, 1), (0, 2), (0, 3), (1, 1), (2, 1), (1, 2), (2, 2)]
mrows = []
for p, q in cands:
    hr2, hr3, mlag = hannan_rissanen(Xc, p, q)
    mle, ll = my_emle(Xc, p, q, hr3)
    res = ARIMA(Xc, order=(p, 0, q), trend="n").fit()
    smpar = np.r_[res.arparams, res.maparams]
    rphi, rth = poly_roots(mle[:p], -1), poly_roots(mle[p:], 1)
    gap = min((abs(a - b) for a in rphi for b in rth), default=np.nan)
    k = p + q + 1
    mrows.append({"model": f"ARMA({p},{q})", "EMLE (own)": np.round(mle, 4).tolist(), "EMLE (statsmodels)": np.round(smpar, 4).tolist(),
                  "HR stage 2": np.round(hr2, 4).tolist(), "HR stage 3": np.round(hr3, 4).tolist(), "logL own": ll, "logL sm": res.llf,
                  "AICc": -2 * ll + 2 * k + 2 * k * (k + 1) / (n - k - 1), "BIC": -2 * ll + k * np.log(n),
                  "AR root mod": fmt_mod(rphi), "MA root mod": fmt_mod(rth), "stationary": bool(np.all(np.abs(rphi) > 1)), "invertible": bool(np.all(np.abs(rth) > 1)),
                  "closest AR-MA root distance": gap, "LB(12) p": acorr_ljungbox(res.resid, lags=[12], model_df=p + q)["lb_pvalue"].iloc[0]})
mt = pd.DataFrame(mrows)
for _, r_ in mt.iterrows():
    print(f"\n{r_['model']}");
    for c in mt.columns[1:]: print(f"   {c:28s} {r_[c]}")
mt.to_csv("q3_arma_estimates.csv", index=False)
print("\nLong AR order used in Hannan-Rissanen stage 1:", mlag)
print("Check of HR against statsmodels (ARMA(1,1), unbiased stage 3):", np.round(np.r_[sm_hr(Xc, ar_order=1, ma_order=1, demean=False, unbiased=True)[0].ar_params, sm_hr(Xc, ar_order=1, ma_order=1, demean=False, unbiased=True)[0].ma_params], 4))
for p in [1, 2, 3, 4]:
    res = ARIMA(Xc, order=(p, 0, 0), trend="n").fit(); k = p + 1
    print(f"AR({p}) exact MLE: AICc={-2*res.llf + 2*k + 2*k*(k+1)/(n-k-1):.2f} BIC={res.bic:.2f} LB(12) p={acorr_ljungbox(res.resid, lags=[12], model_df=p)['lb_pvalue'].iloc[0]:.4f}")

# ---------------- 3. rolling-origin backtest
print("\n=== 3. Rolling-origin (expanding window) backtest ===")
HOR = [1, 3, 6]; FIRST = 96; H = max(HOR)
origins = range(FIRST, len(y) - 1)
ARMA_SPECS = [(1, 0), (2, 0), (3, 0), (0, 1), (0, 2), (0, 3), (1, 1), (2, 1), (1, 2), (2, 2)]
def arma_label(p, q): return f"AR({p})" if q == 0 else (f"MA({q})" if p == 0 else f"ARMA({p},{q})")
names = ["Naive"] + list(SPEC) + [arma_label(*s) for s in ARMA_SPECS]
errs = {(m_, h): {} for m_ in names for h in HOR}; scales = {}
for o in origins:
    train = y.values[:o]; dtr = np.diff(train); scales[o] = (np.mean(np.abs(dtr)), np.mean(dtr ** 2))
    fc = {"Naive": np.repeat(train[-1], H)}
    for name, spec in SPEC.items():
        par, init, _ = ets_fit(train, spec, starts=2); fc[name] = ets_forecast(train, par, spec, init, H)
    lx = np.diff(np.log(train))
    for p, q in ARMA_SPECS:
        res = ARIMA(lx, order=(p, 0, q), trend="c").fit()
        fc[arma_label(p, q)] = train[-1] * np.exp(np.cumsum(res.forecast(H)))
    for h in HOR:
        if o + h - 1 < len(y):
            for m_ in names: errs[(m_, h)][o] = y.values[o + h - 1] - fc[m_][h - 1]
print(f"Origins: first training window {FIRST} months (to {y.index[FIRST-1].date()}), step 1 month, refit at every origin")
bt = []
for h in HOR:
    for m_ in names:
        o_ = sorted(errs[(m_, h)]); e = np.array([errs[(m_, h)][o] for o in o_])
        s1 = np.array([scales[o][0] for o in o_]); s2 = np.array([scales[o][1] for o in o_])
        bt.append((h, m_, len(e), np.mean(np.abs(e) / s1), np.sqrt(np.mean(e ** 2 / s2)), np.mean(np.abs(e)), np.sqrt(np.mean(e ** 2))))
bt = pd.DataFrame(bt, columns=["h", "model", "n", "MASE", "RMSSE", "MAE", "RMSE"]); bt.round(5).to_csv("q3_backtest.csv", index=False)
for h in HOR:
    print(f"\nHorizon {h}"); print(bt[bt.h == h].sort_values("RMSSE").drop(columns="h").round(4).to_string(index=False))

def dm_test(e1, e2, h, power=2):
    """Diebold-Mariano with Harvey-Leybourne-Newbold correction; negative statistic means model 1 is more accurate."""
    d = np.abs(e1) ** power - np.abs(e2) ** power; T = len(d); dc = d - d.mean()
    lrv = dc @ dc / T + 2 * sum(dc[k:] @ dc[:-k] / T for k in range(1, h))
    if lrv <= 0:  # fall back to Bartlett weights when the rectangular estimate is not positive
        lrv = dc @ dc / T + 2 * sum((1 - k / h) * (dc[k:] @ dc[:-k]) / T for k in range(1, h))
    st = d.mean() / np.sqrt(lrv / T) * np.sqrt((T + 1 - 2 * h + h * (h - 1) / T) / T)
    return st, 2 * stats.t.sf(abs(st), T - 1)

dm_rows = []
for h in HOR:
    best = bt[(bt.h == h)].sort_values("RMSSE").model.iloc[0]
    for ref in dict.fromkeys(["Naive", best]):
        for m_ in names:
            if m_ == ref: continue
            o_ = sorted(errs[(m_, h)]); e1 = np.array([errs[(m_, h)][o] for o in o_]); e2 = np.array([errs[(ref, h)][o] for o in o_])
            st, p_ = dm_test(e1, e2, h); dm_rows.append((h, m_, ref, st, p_))
dm = pd.DataFrame(dm_rows, columns=["h", "model", "reference", "DM(HLN)", "p"]); dm.round(5).to_csv("q3_dm_tests.csv", index=False)
print("\nDiebold-Mariano tests (squared-error loss; negative = model better than reference)")
print(dm.round(4).to_string(index=False))
print("\nNumber of tests: %d; Bonferroni threshold %.5f; tests below it: %d" % (len(dm), .05 / len(dm), (dm.p < .05 / len(dm)).sum()))

fig, ax = plt.subplots(1, 3, figsize=(14, 5), sharey=True)
for a, h in zip(ax, HOR):
    d_ = bt[bt.h == h].set_index("model").loc[names]
    a.barh(names, d_.RMSSE, color=["grey"] + ["seagreen"] * len(SPEC) + ["steelblue"] * len(ARMA_SPECS)); a.set_title(f"RMSSE, h={h}"); a.axvline(d_.RMSSE.iloc[0], color="k", ls="--", lw=.8)
ax[0].invert_yaxis(); plt.suptitle("Figure 3: Rolling-origin accuracy (dashed line = naive)"); plt.tight_layout(); plt.savefig("figs/q3_fig3_backtest.png", dpi=150); plt.close()

# ---------------- verification of the own Hannan-Rissanen code against statsmodels with the same long-AR order
print("\n=== Hannan-Rissanen verification (same stage-1 AR order = %d) ===" % mlag)
for p, q in [(1, 1), (2, 1), (1, 2)]:
    mine2, mine3, _ = hannan_rissanen(Xc, p, q)
    for ub in (False, True):
        r_, _ = sm_hr(Xc, ar_order=p, ma_order=q, demean=False, initial_ar_order=mlag, unbiased=ub)
        print(f"  ARMA({p},{q}) {'stage 3' if ub else 'stage 2'}: own {np.round(mine3 if ub else mine2, 4)}  statsmodels {np.round(np.r_[r_.ar_params, r_.ma_params], 4)}")
print("Sensitivity of own stage-2 ARMA(1,1) estimate to the long AR order:")
for m_ in [6, 8, 12, 16, 23, 30]:
    a_, b_, _ = hannan_rissanen(Xc, 1, 1, m=m_); print(f"  m={m_:2d}: stage 2 {np.round(a_,3)}  stage 3 {np.round(b_,3)}")
