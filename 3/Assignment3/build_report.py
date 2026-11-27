"""Builds Assignment3_Report.docx from the outputs of q3_foodprices.py and q4_arima.py (run those first)."""
import sys
import pandas as pd
sys.path.insert(0, "..")
from report_helpers import Report

R = Report("STA3050X Assignment 3: Forecasting Methods and ARIMA Models",
           "STA3050X Applied Time Series and Forecasting | Lecturer: Dr. Alex Mwaniki | Name: ______________  Student ID: ______________\nCode: q3_foodprices.py and q4_arima.py (Python). Full console output: q3_output.txt and q4_output.txt. Random seed 42.")

# ------------------------------------------------ Q3
R.h("Question 3: Time series forecasting methods")
R.h("3.0 Selected unit, series and a data anomaly", 2)
R.p("Source: World Bank Microdata Library catalog 8115, Joint Food Security Monitor, Kenya (open bulk file KEN_JMR_data.zip, version dated 19 October 2026). Unit: Kitui Central sub-county, Kitui county. Series: food_prices_original, monthly, January 2009 to September 2026 (213 values, none missing).")
R.p("Two points about what this series is. It is a food price index-type measure in the monitor's food price indicator, not the shilling price of one named staple such as maize, so conclusions apply to this indicator. The monitor states that it draws on public data and statistical modelling, so values may be estimates rather than direct market observations.")
R.p("Anomaly: the series rises from 1.32 in December 2022 to 6.46 in January 2024 and falls back to 1.83 by June 2024. The same pattern appears across the country: the ratio of January 2024 to December 2022 has a median of 6.19 over all 290 sub-counties (range 2.82 to 14.08). A smooth rise and collapse of this size looks to me like a problem in the source estimates rather than a real price movement, but I have not been able to confirm this with the data producer. I therefore model January 2009 to December 2022 (168 months). This is a judgement call, and results do not apply to the excluded period. The series already moves up in early 2023, which is why the whole of 2023 onward is left out.")
R.fig("figs/q3_fig1_series.png", "Figure 1: Full series with the excluded period shaded, and the analysis window.", 6.0)

R.h("3.1 Exponential smoothing in innovations state-space (ETS) form", 2)
R.p("l = level, b = trend, s = seasonal state, m = 12, phi = damping, e_t = innovation.")
R.eq("SES  ETS(A,N,N)    y_t = l_{t-1} + e_t\n                   l_t = l_{t-1} + a e_t\nHolt ETS(A,A,N)    y_t = l_{t-1} + b_{t-1} + e_t\n                   l_t = l_{t-1} + b_{t-1} + a e_t;      b_t = b_{t-1} + beta e_t\nDamped ETS(A,Ad,N) y_t = l_{t-1} + phi b_{t-1} + e_t\n                   l_t = l_{t-1} + phi b_{t-1} + a e_t;  b_t = phi b_{t-1} + beta e_t\nHW add ETS(A,A,A)  y_t = l_{t-1} + b_{t-1} + s_{t-m} + e_t\n                   l_t = l_{t-1} + b_{t-1} + a e_t;      b_t = b_{t-1} + beta e_t;   s_t = s_{t-m} + gamma e_t\nHW mult ETS(M,A,M) y_t = (l_{t-1} + b_{t-1}) s_{t-m} (1 + e_t)\n                   l_t = (l_{t-1} + b_{t-1})(1 + a e_t); b_t = b_{t-1} + beta (l_{t-1} + b_{t-1}) e_t;   s_t = s_{t-m} (1 + gamma e_t)")
R.eq("concentrated -2 log L  =  n log(sum e_t^2)  [ + 2 sum log|mu_t| for multiplicative errors ]   (constants dropped)")
R.p("All models are fitted to the price level (the multiplicative form needs positive values, which log prices here would not guarantee). Parameters are optimised with L-BFGS-B from several starting points, in the usual region beta <= alpha and gamma <= 1 - alpha, with phi in [0.80, 0.98]. For additive errors, minimising this likelihood is the same as minimising one-step squared errors, and the table confirms identical alpha values. It is not the same for the multiplicative model (alpha 0.80 by likelihood, 0.69 by squared error). Initial states come from a classical decomposition of the first 36 months: a centred 2x12 moving-average trend, a straight line through it for l0 and b0 (l0 = 0.593, b0 = 0.0052), and normalised monthly averages for the seasonal states. Initial states are held fixed, not optimised. The AICc column counts the smoothing parameters and the variance only.")
R.table("q3_ets_parameters.csv", 4, 7.5)
R.p("Interpretation: beta sits at its lower bound (0.0001), so the slope hardly updates from its initial value, and phi sits at its lower bound (0.80), so the damped model removes the trend quickly. SES has the lowest AICc*. Both seasonal models fit worse in sample (higher -2 log L* and one-step RMSE), giving no evidence of useful monthly seasonality in this series. Ljung-Box at lag 12 shows no significant residual autocorrelation for any model (p > 0.2).")

R.h("3.2 AR, MA and ARMA estimation", 2)
R.p("Transform: X_t = log y_t - log y_{t-1}. The log price is non-stationary (ADF p = 0.60; KPSS 1.63, p = 0.01) and X_t is stationary (ADF p < 0.001; KPSS 0.033, p = 0.10). X_t has mean 0.0035, standard deviation 0.067 and lag-1 autocorrelation -0.13. The estimators below use demeaned X_t.")
R.fig("figs/q3_fig2_acf.png", "Figure 2: Transformed series with its ACF and PACF.", 6.3)
R.eq("AR(p)      X_t = sum phi_i X_{t-i} + e_t;      stationary if all roots of phi(z) = 1 - sum phi_i z^i have |z| > 1\nMA(q)      X_t = e_t + sum theta_j e_{t-j};    invertible if all roots of theta(z) = 1 + sum theta_j z^j have |z| > 1\nYule-Walker  Gamma_p phi = gamma_p;     CLS  least squares of X_t on its p lags, conditional on the first p values\nKalman     a_{t+1} = T a_t + R e_{t+1},  X_t = [1,0,...] a_t,  P_0 solves P = T P T' + R R'\n           log L = -1/2 [ n log(2 pi s2) + sum log F_t + n ],   s2 = (1/n) sum v_t^2 / F_t   (v_t, F_t: innovation and its scaled variance)")
R.p("AR estimates:")
R.table("q3_ar_estimates.csv", 5)
R.p("Yule-Walker and CLS are close at every order, and all roots lie outside the unit circle.")
R.p("MA and ARMA. Exact maximum likelihood uses my own Kalman filter (arma_exact_loglik) optimised with Nelder-Mead; log-likelihoods and estimates agree with statsmodels (estimates within about 0.002). Hannan-Rissanen (HR): stage 1 fits a long AR(23) by Yule-Walker to approximate the innovations; stage 2 regresses X_t on its lags and lagged estimated innovations; stage 3 filters the stage-2 residuals and regresses them to obtain a bias correction.")
m = pd.read_csv("q3_arma_estimates.csv")
R.table(m[["model", "EMLE (own)", "EMLE (statsmodels)", "HR stage 2", "HR stage 3"]], 4, 7.5)
R.p("Fit, roots and redundancy:")
R.table(m[["model", "AICc", "BIC", "AR root mod", "MA root mod", "stationary", "invertible", "closest AR-MA root distance", "LB(12) p"]].fillna("-"), 3, 7.5)
R.bullets(["All maximum-likelihood fits are stationary and invertible.",
           "ARMA(1,1) has the lowest AICc (-433.7) among these and the AR(1) to AR(4) fits, but its MA root (1.049) is close to the unit circle and close to its AR root (distance 0.19). AR and MA factors that nearly cancel indicate weak identification: HR stage 2 gives (0.20, -0.35), stage 3 (0.53, -0.69) and exact likelihood (0.80, -0.95). Its out-of-sample accuracy is also the weakest of the ARMA family at several horizons. I do not prefer it despite the AICc.",
           "MA(2) (AICc -430.5) and AR(2) (-430.6) are safer parsimonious choices. ARMA(1,1) also has the lowest BIC (-424.5), narrowly ahead of MA(1) (-423.5), so the case against it rests on weak identification and forecast accuracy, not on the information criteria.",
           "HR against exact likelihood: close for MA(1) (-0.167 against -0.169) and for ARMA(1,2) after stage 3. It is poor for ARMA(1,1), ARMA(2,1) and ARMA(2,2). For ARMA(2,2) stage 3 produces explosive AR values (-2.19, 1.21), which are not usable; my code guards only MA invertibility at stage 3, so stationarity must also be checked.",
           "Verification: with the same AR(23) first stage, my stage-2 estimates equal statsmodels' for ARMA(1,1) and ARMA(1,2) and differ by up to 0.034 for ARMA(2,1). Stage 3 does not match statsmodels, whose bias-correction step is implemented differently; I did not reconcile the two. The exact-likelihood results are the reference."])

R.h("3.3 Rolling-origin benchmark", 2)
R.p("Expanding window: the first training window is 96 months (to December 2016), the origin moves one month at a time, and every model is re-estimated at each origin. ARMA models are fitted by exact likelihood to the log differences with a constant and converted back to price levels (exp of the cumulative forecast, with no bias adjustment). A naive (random walk) forecast is the benchmark.")
R.eq("MASE  = mean( |e| / Q1 ),            Q1 = in-sample mean |y_t - y_{t-1}| of that training window\nRMSSE = sqrt( mean( e^2 / Q2 ) ),    Q2 = in-sample mean (y_t - y_{t-1})^2 of that training window")
bt = pd.read_csv("q3_backtest.csv")
for h in [1, 3, 6]:
    R.p(f"Horizon h = {h}:"); R.table(bt[bt.h == h].sort_values("RMSSE").drop(columns="h"), 4, 7.5)
R.fig("figs/q3_fig3_backtest.png", "Figure 3: RMSSE by model and horizon.", 6.4)
R.p("Because the scale is the one-step in-sample naive error, values above 1 at h = 3 and h = 6 are expected and do not by themselves mean a model is worse than naive at that horizon.")
R.p("Diebold-Mariano (DM) tests use squared-error loss with the Harvey-Leybourne-Newbold small-sample correction and h - 1 autocovariances (Bartlett weights if the variance estimate is not positive). A negative statistic means the model is more accurate than the reference. Each model is compared with naive and with the best model at that horizon.")
dm = pd.read_csv("q3_dm_tests.csv")
R.p("Comparisons with p < 0.10:"); R.table(dm[dm.p < .10], 4, 8)
R.p("All 90 tests are in q3_dm_tests.csv.")
R.h("3.4 Conclusions for Question 3", 2)
R.bullets(["h = 1: ARMA(2,1) has the lowest RMSSE (0.942 against 0.963 for naive, about 2% better), and several AR and MA models are almost the same. No difference from naive is significant.",
           "h = 3 and h = 6: SES is best (1.352 and 1.641 against 1.368 and 1.669 for naive); the damped trend is practically identical. At h = 6, SES and damped Holt beat naive at the unadjusted 5% level (p = 0.003), but the gain is under 2%.",
           "Seasonal Holt-Winters models are worst or nearly worst at every horizon; the multiplicative form is significantly worse than naive at h = 6 (p = 0.026, unadjusted).",
           "With 90 tests none passes a Bonferroni threshold (0.00056). The honest conclusion is that this series behaves nearly like a random walk, and no method gives a practically important and statistically secure improvement. For operational use I would choose SES: simple, best at the longer horizons and close to the best at one step.",
           "The tests compare nested models in several cases, where the DM distribution is only approximate, and the overlapping multi-step errors and about 70 origins limit power."])

# ------------------------------------------------ Q4
R.h("Question 4: ARIMA models")
R.h("4.0 Series", 2)
R.p("Source: Monash Time Series Forecasting Repository, FRED-MD dataset (Zenodo record 4654833), series T19: 728 monthly values, January 1959 to August 2019, from 67,936 to 163,922, none missing. The file identifies series only by code, so I do not assign it an economic name. Note a discrepancy: the repository description says the series are differenced and log-transformed, but the values of T19 are clearly in levels (strictly positive and trending upward), so I treat them as levels and apply my own log transform.")

R.h("4.1 Box-Jenkins identification and search", 2)
R.table(pd.DataFrame([("0 (with trend)", 0.492, "0.997", 0.994, "0.010"), ("1", -3.101, "0.026", 2.824, "0.010"), ("2", -11.458, "< 0.001", 0.045, "0.100")], columns=["differences of log", "ADF stat", "ADF p", "KPSS stat", "KPSS p"]))
R.p("The level is non-stationary. After one difference the tests conflict (ADF rejects a unit root, KPSS strongly rejects stationarity). Repeated KPSS testing selects d = 2.")
R.p("A warning must be taken seriously: after two differences the lag-1 autocorrelation is -0.589, and values below -0.5 are a classic sign of over-differencing. The PACF decays gradually (-0.589, -0.418, -0.296), consistent with a moving-average component. I therefore tested the choice directly against d = 1 (section 4.4) rather than rely on the unit-root rule.")
R.fig("figs/q4_fig1_ident.png", "Figure 4: Log series, second difference, and its ACF and PACF.", 6.2)
R.p("Search: all ARMA(p,q) for the twice-differenced series with p, q from 0 to 5, with and without a constant (72 models, 66 converged; non-converged fits are excluded). With d = 2 a constant would imply a quadratic trend in log level, which is theoretically unattractive, and the leading models have none.")
g = pd.read_csv("q4_grid.csv"); g = g[g.converged]
for c in ["AICc", "BIC"]:
    R.p(f"Top five by {c}:"); R.table(g.nsmallest(5, c)[["p", "q", "drift", "AIC", "AICc", "BIC"]], 2)
R.p("A stepwise search in the style of Hyndman and Khandakar, minimising AICc, ends at ARIMA(3,2,3) after 20 fits (AICc 83.89). It is a local optimum above the grid minimum (82.95).")
R.eq("AIC = -2 log L + 2k      AICc = AIC + 2k(k+1)/(n - k - 1)      BIC = -2 log L + k log n")
R.p("Why the criteria differ: AICc adds a finite-sample correction that grows as k approaches n, and BIC charges log n per parameter. Moving from 8 to 9 parameters costs 2.00 (AIC), 2.05 (AICc) and 6.59 (BIC) at n = 726, but 2.00, 2.78 and 4.09 at n = 60. With this long series AICc and AIC therefore rank models almost identically (the top five are the same), and only BIC is much more parsimonious. AICc matters for short series.")
R.p("Screening for degenerate fits: the minimum-AICc model ARIMA(3,2,5) has AR and MA roots only 0.008 apart (AR moduli 1.002, 1.002, 1.089; MA 1.007, 1.007, 1.028, 1.080, 3.20). These factors nearly cancel, which indicates over-parameterisation and unreliable standard errors. The same applies to the next three AICc models and to the stepwise result ARIMA(3,2,3) (root distance 0.011, AR root 1.003). I rejected fits with AR-MA root distance of 0.10 or less, or an AR root modulus of 1.01 or less. Top two candidates: ARIMA(5,2,1), the best admissible model by AICc (84.20), and ARIMA(0,2,2), the best by BIC (105.08). Both have no constant.")

R.h("4.2 Diagnostic checking", 2)
R.p("Models are fitted to 100 times the second difference of the log series. Standardised innovations z_t = e_t / sigma_t come from the Kalman filter. The Ljung-Box degrees of freedom are m - p - q.")
for i, nm in [(1, "ARIMA(5,2,1)"), (2, "ARIMA(0,2,2)")]:
    t = pd.read_csv(f"q4_params_model{i}.csv").rename(columns={"Unnamed: 0": "parameter"}); R.p(nm + " parameters:"); R.table(t, 4)
R.table("q4_diagnostics.csv", 4, 8)
R.fig("figs/q4_fig2_diag.png", "Figure 5: Diagnostics for ARIMA(5,2,1).", 6.4)
R.fig("figs/q4_fig3_diag.png", "Figure 6: Diagnostics for ARIMA(0,2,2).", 6.4)
R.bullets(["Serial correlation: ARIMA(5,2,1) passes at m = 12 (p = 0.29) but fails at m = 24 and 36 (p = 0.008 and 0.004), mostly because of a spike at lag 24 (-0.164). ARIMA(0,2,2) fails at all three horizons. Neither model leaves white noise. The lag-24 spike suggests remaining periodic structure; a seasonal term is a natural extension that I did not fit.",
           "ARCH: Engle's LM test (p from 0.54 to 0.98) and Ljung-Box on z squared (p from 0.06 to 0.31) do not reject at 5%, although some values are borderline. This does not mean constant variance: the residual standard deviation falls from about 1.12 in the first half to 0.85 in the second. Lag-based ARCH tests are not designed to detect such a one-off change.",
           "Normality: strongly rejected (Jarque-Bera about 270 to 280, Shapiro-Wilk p < 1e-9). Skewness is near zero but excess kurtosis is about 3, with 7 values beyond 3 standard deviations against about 2 expected. The largest (about 5.4) is in January 2000; I have not verified its cause.",
           "Overfitting: in ARIMA(5,2,1) the AR(3) term is not significant at 5% (t = -1.71) while AR(5) is (t = -4.27); all terms of ARIMA(0,2,2) are highly significant. The MA roots near the unit circle (1.04 and 1.03) reflect the second difference partly being undone by the MA part.",
           "Choice: ARIMA(5,2,1) for forecasting, because it has better AICc and clearly better residual whiteness. ARIMA(0,2,2) is the parsimonious alternative preferred by BIC. The remaining misspecification is a stated limitation."])

R.h("4.3 Multi-step forecasts, intervals and calibration", 2)
R.eq("psi(B) = theta(B) / [ phi(B) (1 - B)^d ],   psi_0 = 1\nVar(y_{T+h} - yhat_{T+h|T}) = sigma^2 sum_{j<h} psi_j^2        (log scale)\ninterval = exp( log-forecast +/- z * s.e. ),   z = 1.2816 (80%) or 1.96 (95%)")
R.p("The psi weights come from my psi_weights recursion; the first are 1, 0.722, 0.705, 0.720, reaching 1.104 at h = 24. For parameter uncertainty and non-Gaussian errors I also simulate: parameters are drawn from their asymptotic normal distribution (keeping only stationary and invertible draws) and future shocks are resampled from the centred empirical residuals. At h = 24 the simulated log-scale standard error is 0.0118 against 0.0110 from the psi weights.")
f = pd.read_csv("q4_forecast.csv", index_col=0, parse_dates=[0]).iloc[[0, 2, 5, 11, 17, 23]]
f.insert(0, "month", [d.strftime("%b %Y") for d in f.index])
R.table(f[["month", "point", "lo80 psi", "hi80 psi", "lo95 psi", "hi95 psi", "lo80 sim", "hi80 sim", "lo95 sim", "hi95 sim"]], 0, 7.5)
R.fig("figs/q4_fig4_forecast.png", "Figure 7: 24-month forecast of T19 with both interval types.", 6.2)
R.p("The point is the exponential of the log forecast, which is a median-type forecast on the original scale.")
R.p("Rolling coverage: 47 origins from September 1994 to September 2017, every six months, horizons 1 to 24, with parameters re-estimated and orders held fixed. Because the orders were chosen using the full sample, this is somewhat optimistic.")
R.table("q4_coverage.csv", 4, 8)
R.fig("figs/q4_fig5_coverage.png", "Figure 8: Empirical coverage by horizon.", 6.0)
R.bullets(["Over all horizons the Gaussian psi intervals cover 84.8% (nominal 80%) and 96.7% (nominal 95%): slightly too wide overall. At h = 1 they cover 93.6% and 100%, clearly too wide at short range.",
           "The simulation intervals are wider on average and cover more (88.7% and 97.5%), so they do not improve calibration here.",
           "The overall figures hide instability. By origin period (Gaussian intervals), 80% and 95% coverage is 0.84 and 0.98 for 1994-2000, 0.93 and 0.997 for 2001-2007, only 0.50 and 0.80 for 2008-2010, and 0.93 and 0.997 for 2011-2017. The intervals are too wide in calm periods and badly over-confident around 2008-2010. A constant error variance cannot adapt.",
           "Uncertainty about these rates is large. Even if the 47 origins were independent, the standard error would be about 0.058 at 80% and 0.032 at 95%; overlapping 24-month windows make the true uncertainty larger, and the 2008-2010 group has only 6 origins."])

R.h("4.4 Sensitivity to the differencing order", 2)
R.p("The best admissible d = 1 model by AICc is ARIMA(2,1,2) with drift (information criteria cannot be compared across different d). Its residuals fail Ljung-Box far more badly (p = 0.0002 at m = 12 and below 1e-7 at m = 24 and 36). On the same 47 origins:")
R.table("q4_d_sensitivity.csv", 4)
R.p("At h = 24 the d = 2 model has a smaller log-scale RMSE (0.0107 against 0.0184) and much better 95% coverage (94% against 77%), with similar interval width. At h = 1 the two are equal in RMSE. The evidence supports keeping d = 2 despite the negative lag-1 autocorrelation; a plausible reading is that the series' average growth rate changes slowly over time, which d = 2 follows and a fixed drift does not.")

R.h("References and AI-use note")
R.bullets(["Hyndman, R. J., Koehler, A. B., Ord, J. K. and Snyder, R. D. (2008). Forecasting with Exponential Smoothing: The State Space Approach. Springer.",
           "Box, G. E. P., Jenkins, G. M., Reinsel, G. C. and Ljung, G. M. (2015). Time Series Analysis: Forecasting and Control (5th ed.). Wiley.",
           "Brockwell, P. J. and Davis, R. A. (2016). Introduction to Time Series and Forecasting (3rd ed.). Springer.",
           "Hannan, E. J. and Rissanen, J. (1982). Recursive estimation of mixed autoregressive-moving average order. Biometrika, 69, 81-94.",
           "Hyndman, R. J. and Koehler, A. B. (2006). Another look at measures of forecast accuracy. International Journal of Forecasting, 22, 679-688.",
           "Diebold, F. X. and Mariano, R. S. (1995). Journal of Business and Economic Statistics, 13, 253-263; Harvey, D., Leybourne, S. and Newbold, P. (1997). International Journal of Forecasting, 13, 281-291.",
           "Hyndman, R. J. and Khandakar, Y. (2008). Automatic time series forecasting. Journal of Statistical Software, 27(3).",
           "Godahewa, R. et al. (2021). Monash Time Series Forecasting Archive. McCracken, M. W. and Ng, S. (2016). FRED-MD. Journal of Business and Economic Statistics, 34, 574-589.",
           "World Bank Microdata Library, Joint Food Security Monitor, Kenya, catalog 8115 (include the attribution stated in the catalog metadata)."])
R.p("AI use: Claude Code (Anthropic, Claude Sonnet 5.5) wrote the code and a draft of this report. State here what you did yourself, following your course rules, and make sure you can explain the code and results.")
R.save("Assignment3_Report.docx"); print("saved Assignment3_Report.docx")
