"""Builds CAT2_Report.docx from the outputs of q1_nairobi.py and q2_delhi.py (run those first)."""
import sys
import pandas as pd
sys.path.insert(0, "..")
from report_helpers import Report

R = Report("STA3050X CAT 2: Decomposition, Stationarity, Differencing and Autocorrelation",
           "STA3050X Applied Time Series and Forecasting | Lecturer: Dr. Alex Mwaniki | Name: ______________  Student ID: ______________\nCode: q1_nairobi.py and q2_delhi.py (Python). Full console output: q1_output.txt and q2_output.txt. Random seed 42.")

# ------------------------------------------------ Q1
R.h("Question 1: Visualising and decomposing time series data")
R.h("1.0 Data, preprocessing and a binding limitation", 2)
R.p("Source: Kaggle, johnkiriba/nairobi-weather-data. The file has 366 daily rows from 14 May 2024 to 14 May 2025, with no missing or duplicated dates. Only preciptype has missing values (102); it is not used. Temperatures were converted from Fahrenheit to Celsius and rainfall from inches to millimetres. Time interpolation is applied as a safeguard but fills nothing.")
R.p("Limitation that shapes the whole question: there is only one year of data. An annual season cannot be separated from the trend (STL needs at least two full cycles), and a 365-day lag leaves a single pair of observations. Where the question asks for annual behaviour, this report says what the data can and cannot support and does not borrow outside data.")

R.h("1.1 Sequence and lag diagnostics", 2)
R.fig("figs/q1_fig1_sequence.png", "Figure 1: Temperature with 31-day rolling mean and IQR, rainfall, humidity and dew point.")
R.fig("figs/q1_fig2_lags.png", "Figure 2: Lag scatter plots for k = 1, 7, 30 and 365.", 5.2)
R.table(pd.DataFrame([("1", 365, "0.859"), ("7", 359, "0.636"), ("30", 336, "0.414"), ("365", 1, "undefined")], columns=["lag k (days)", "usable pairs", "correlation"]))
R.p("Persistence is strong at one day and decays steadily. The lag-30 correlation of 0.41 reflects slow seasonal movement as well as short-term persistence. At lag 365 there is one point, so no correlation exists. This panel is shown because it is required, but it carries no information.")
R.p("Bimodal seasons. East Africa conventionally has long rains around March to May and short rains around October to December. In this file monthly totals rise in March and April (43.5 and 37.1 mm; May has only 14 days: 29.1 mm) and in November (36.0 mm), with dry months in August (1.5 mm) and February (0.3 mm). The signature is not clean: July (40.3 mm) is wetter than April, and October (14.8 mm) and December (13.6 mm) are weak. The total of 308 mm looks low for Nairobi in my general understanding, so the rainfall field should be checked against a gauge record before any climatological claim. Moisture gives a clearer transition signal: mean dew point falls to 10.1 C in February and recovers to 14.6 C in April, and mean humidity rises from 51% to 73% over the same months.")
R.p("A low-parameter check (sine and cosine waves fitted by least squares) gives partial support:")
R.table(pd.DataFrame([("temperature", .504, .080, .584), ("dew point", .062, .250, .311), ("humidity", .203, .147, .349), ("rain, 15-day smoothed", .157, .154, .310)], columns=["series", "R2 annual wave", "R2 half-year wave", "R2 both"]))
R.p("Temperature is mainly a one-cycle-per-year signal. Dew point has a clearly larger half-year component, and humidity and rain have sizeable half-year components, which is what two wet seasons would produce. With one year of data this is descriptive evidence, not proof of a repeating cycle.")
R.p("Regime shifts. Binary segmentation for changes in mean (a split is accepted only if it beats a BIC-style penalty, with the sample size reduced for lag-1 autocorrelation; minimum segment 30 days) finds three temperature regimes: 14 May to 17 June 2024 (mean 19.62 C), 18 June to 7 September 2024 (17.90 C, the cool season) and 8 September 2024 to 14 May 2025 (20.57 C). No mean shift in dew point passes the same criterion. These are shifts within a seasonal year; one year cannot distinguish them from a change of climate regime.")

R.h("1.2 STL and MSTL", 2)
R.p("Model: Y_t = T_t + S_t + R_t. I implemented STL from first principles (functions loess, my_stl and my_mstl):")
R.eq("local weight  w_i(x0) = (1 - (|x_i - x0| / h)^3)^3 * rho_i     (tricube kernel x robustness weight)\ninner loop    1 detrend Y - T\n              2 loess each cycle-subseries (span s.window), extended one period each side\n              3 low-pass: MA(period), MA(period), MA(3), loess\n              4 S = C - L\n              5 T = loess(Y - S)\nouter loop    rho_t = (1 - (|R_t| / (6 median|R|))^2)^2, zero beyond 1     (Tukey biweight)\nMSTL          for each period: add back its season, re-run STL, subtract the new season; iterate twice")
R.p("Defaults: inner = 2, outer = 5, s.window = 11 (weekly), trend window = smallest odd integer at least 1.5p / (1 - 1.5 / s.window), low-pass window = smallest odd integer at least p. Assumptions: additive components, a smooth trend and slowly changing seasonal patterns. For the weekly period my code agrees closely with statsmodels STL (correlation 0.999 for trend, 0.975 for seasonal and 0.989 for remainder; mean absolute differences 0.025 to 0.040 C). I attribute the small differences to interpolation shortcuts and boundary handling.")
R.fig("figs/q1_fig7_stl7.png", "Figure 3: Weekly STL of temperature (the identifiable decomposition).", 5.8)
R.p("Weekly STL gives F_T = 0.837 and F_S = 0.197, and 23 days receive robustness weights below 0.5. Weather has no physical reason to follow a seven-day week, so the weak weekly component should be read as noise. It serves as a useful negative control.")
R.p("MSTL with periods 7 and 183 (a semi-annual period, so that two cycles barely fit into 366 days) is not identifiable in practice. Each position in the 183-day cycle has only two observations, so the cycle-subseries loess can fit them exactly.")
R.fig("figs/q1_fig3_mstl.png", "Figure 4: MSTL(7, 183). The straight trend, noisy 183-day component and mostly zero remainder show the failure.", 5.8)
R.p("The symptoms are clear: the remainder is zero on most days, the 183-day component contains day-to-day noise, F_S(183) = 0.930 only because noise has been absorbed into the season, and my result disagrees with statsmodels (trend correlation 0.635, remainder correlation 0.059). I report the MSTL implementation as required but draw no climatic conclusion from it. At least two annual cycles, and preferably five or more, would be needed to estimate weekly and annual components together.")
R.fig("figs/q1_fig4_robust.png", "Figure 5: Effect of an artificial +8 C spike on three days on the weekly STL trend.", 5.8)
R.p("The robustness weights work as intended: the largest distortion of the trend is 3.42 C without them and 0.43 C with five outer iterations, about eight times smaller.")

R.h("1.3 Additive or log-additive, variance attribution and sensitivity", 2)
R.p("The case for a log transform is that variance grows with the level. These data show the opposite: the correlation between the 31-day rolling mean and standard deviation is -0.695 for humidity and -0.666 for dew point, and the slope of log(sd) on log(mean) over 30-day blocks is -1.63 and -2.31 (a log transform is ideal near +1). Humid periods are less variable than dry ones, so a log transform is not justified.")
R.p("F_T = max(0, 1 - Var(R) / Var(T + R)) and F_S = max(0, 1 - Var(R) / Var(S + R)), each computed on the model's own scale.")
R.table("q1_variance_attribution.csv")
R.fig("figs/q1_fig5_resid.png", "Figure 6: Weekly-plus-183-day remainders against fitted level.", 5.6)
R.p("With weekly STL the two forms are similar (humidity F_T 0.759 additive and 0.784 log; dew point 0.775 and 0.723; F_S about 0.1 everywhere). The MSTL columns, the RMSE column and the last correlation column use the non-identifiable 183-day decomposition and should not be used for model choice; the large log-additive humidity RMSE (5.74 against 2.17) comes from that instability. I choose the additive model because of the variance behaviour above, its simplicity and its interpretation in the original units.")
R.p("Sensitivity (humidity, additive):")
R.table("q1_sensitivity.csv")
R.fig("figs/q1_fig6_sensitivity.png", "Figure 7: F_T and F_S against s.window.", 5.6)
R.bullets(["Period 7: F_T is fairly stable (0.735 to 0.793) as s.window goes from 7 to 101, while F_S falls from 0.122 to 0.040 because a wider window forces the weekly pattern to be nearly constant.",
           "Period 7, robustness: with no outer iterations F_S is about 0.22; with 5 it is about 0.09 and with 15 about 0.07. Much of the apparent weekly signal depends on a few unusual days. Extra inner iterations change almost nothing, so the inner loop converges quickly.",
           "Period 183: results swing widely and not monotonically (for example F_T from 0.107 to 0.771 across s.window), and without robustness iterations F_T and F_S are exactly 1.000, a perfect fit with no remainder. This is the clearest evidence that the component is not identified."])
R.h("1.4 Conclusions for Question 1", 2)
R.p("Temperature is strongly persistent, with a cool season from late June to early September and a warmer regime afterwards. Moisture variables show half-year structure consistent with two rainy seasons, although the rainfall record is not clean. Robust STL contains spikes well. Annual and semi-annual STL decompositions cannot be trusted with one year of data.")

# ------------------------------------------------ Q2
R.h("Question 2: Stationarity, differencing and autocorrelation")
R.h("2.0 Data quality", 2)
R.p("Source: Kaggle, sumanthvrao/daily-climate-time-series-data. I joined the training and test files into 1,575 daily values (1 January 2013 to 24 April 2017). 1 January 2017 is in both files with different values; I kept the test-file row. After joining, meanpressure has 10 physically impossible values (outside 960 to 1050 hPa, for example -3.04 and 7679.33), one of them in that retained row (59 hPa). I set them to missing and interpolated in time.")
R.fig("figs/q2_fig1_series.png", "Figure 8: meantemp, raw meanpressure and cleaned meanpressure.", 5.8)
R.p("Cleaning is essential. On the raw pressure series ADF gives -39.5 (p < 0.001), which suggests an extremely stationary series only because the spikes make it behave like noise.")

R.h("2.1 ADF and KPSS", 2)
R.eq("ADF   dY_t = a (+ b t) + g Y_{t-1} + sum_{i=1..k} d_i dY_{t-i} + e_t     H0: g = 0 (unit root)\nKPSS  Y_t = deterministic part + random walk r_t + stationary error       H0: variance of the random-walk shocks = 0")
R.p("The ADF lag length k is chosen by BIC, AIC and the modified AIC of Ng and Perron (my function maic_lag, an OLS version with a constant, not the GLS-detrended version), with a maximum of floor(12 (n/100)^0.25). KPSS uses the automatic bandwidth; statsmodels reports its p-values only within 0.01 to 0.10.")
R.table("q2_unit_root_tests.csv", 4)
R.p("The decision depends on lag choice. With BIC (4 or 5 lags) ADF rejects a unit root at 5% (temperature p = 0.014, pressure p = 0.028). With AIC or MAIC (10 lags) it does not (p = 0.149 and 0.160), and with a trend term it does not reject at 5% either. KPSS with the automatic bandwidth (25 lags) does not reject for either series.")
R.p("The bandwidth also matters for KPSS: with 4 lags the statistic is 0.555 for temperature and 0.590 for pressure, above the 5% value of 0.463, so KPSS rejects. ADF-AIC (does not reject) with 4-lag KPSS (rejects) is exactly the case in the question. ADF-BIC with 4-lag KPSS means both reject, which is also a conflict. A long bandwidth reduces KPSS power; a short one over-rejects when a series is strongly autocorrelated.")
R.p("What the combinations mean (Monte Carlo, 500 replications, n = 1,500, ADF with 5 lags, KPSS automatic bandwidth):")
R.table("q2_monte_carlo.csv")
R.bullets(["ADF does not reject and KPSS rejects: this happened for 94.6% of true random walks and almost never otherwise in this design, so it points to a unit root (a stochastic trend).",
           "Near unit root, phi = 0.98: ADF almost always rejects at this sample size, but KPSS also rejects about half the time. Persistence this high looks non-stationary to KPSS, so both tests reject in 49% of runs.",
           "A level break or a deterministic trend around AR(0.5) noise: both tests rejected in every run. KPSS reacts to the unmodelled shift or trend, while ADF with a constant still sees strong mean reversion in this design. A trend-stationary process should be tested with a trend term. With more persistent noise or other break designs, ADF is known to lose power and fail to reject (Perron, 1989); my simulation did not cover that case.",
           "Failing to reject is not evidence for a null hypothesis; it may only reflect low power."])
R.p("Why the real series behave this way: the dominant feature is the annual cycle. After regressing out two annual harmonics and a linear trend (R2 = 0.908 and 0.891), both series are clearly stationary (ADF p < 1e-24, KPSS p of at least 0.10), with lag-1 autocorrelation of only 0.72 and 0.77, far from 0.98. A Zivot-Andrews test allowing one level break does not reject a unit root (temperature p = 0.61, break March 2015; pressure p = 0.78), but it does not model seasonality, so it is not proof of a unit root. My reading is that the apparent near-unit-root behaviour (raw lag-1 autocorrelation 0.97) comes mainly from seasonality, not from a stochastic trend or a structural break.")

R.h("2.2 Integer and fractional differencing", 2)
R.eq("(1 - B)^d = sum_k C(d,k) (-B)^k,   C(d,k) = Gamma(d+1) / (Gamma(k+1) Gamma(d-k+1))\nweights:  w_0 = 1,  w_k = -w_{k-1} (d - k + 1) / k     fixed window: keep terms while |w_k| >= 0.001")
R.p("The recursion (frac_weights) matches the Gamma-function formula to within 8.6e-17 over 50 terms. The same fixed window is applied to every observation, and the first (window length minus one) observations are lost.")
for c in ["meantemp", "meanpressure"]:
    R.p(c + " (automatic KPSS bandwidth):"); R.table(f"q2_differencing_{c}.csv", 4)
R.p("Taken literally, the minimum order with KPSS non-rejection is d* = 0 for both series, because the original series already passes with the automatic bandwidth (statistics 0.115 and 0.122). The 0.01 printed in the tables and Figure 9 is only the first point of my search grid and is not a meaningful differencing order. Because the criterion is driven by the bandwidth, I report how d* changes:")
R.table("q2_bandwidth_sensitivity.csv", 4)
R.p("With 4 lags d* is 0.02 for temperature and 0.45 for pressure (correlation with the original 0.9998 and 0.614). As a second criterion, the smallest d at which ADF with AIC lag choice rejects at 5% (and keeps rejecting for the next two grid steps) is 0.23 for temperature (correlation 0.900, p = 0.049, marginal) and 0.18 for pressure (0.941, p = 0.049).")
R.p("Geweke-Porter-Hudak (GPH) estimates regress the log periodogram on -log(4 sin^2(w/2)) over the first m frequencies. On raw data d is 0.57 to 0.74, inflated by the annual cycle (and above 0.9 when estimated through the first difference). On deseasonalised temperature it is 0.22 to 0.24 in all three versions, and on deseasonalised pressure -0.04 to 0.09, effectively zero.")
R.fig("figs/q2_fig2_fracdiff.png", "Figure 9: KPSS statistic and memory (correlation with the original) against d, and the differenced series.", 6.2)
R.p("Trade-off: the first difference removes almost all memory (correlation with the original about 0.11) and, for temperature, introduces negative lag-1 autocorrelation (-0.156). The seasonal difference loses 365 observations (23%), keeps correlation of only 0.14 to 0.19 and still has lag-1 autocorrelation of 0.73 to 0.75; for pressure KPSS rejects it (0.81, p = 0.01). Small fractional orders keep over 90% correlation. Recommendation: first remove the annual cycle explicitly (harmonics). For temperature a fractional d near 0.23 is then supported by GPH (0.22 to 0.24), and it matches the ADF-AIC threshold on the raw series (0.23). The two come from different data treatments, so the agreement is encouraging but not proof. For pressure, the deseasonalised data need no fractional differencing. Under the automatic bandwidth d* does not change with the weight threshold (0.01, 0.001, 0.0005), but that is trivial because the undifferenced series already passes.")

R.h("2.3 ACF and PACF by Durbin-Levinson", 2)
R.eq("r_h = sum (x_t - m)(x_{t-h} - m) / sum (x_t - m)^2\nphi_kk = (r_k - sum_{j<k} phi_{k-1,j} r_{k-j}) / (1 - sum_{j<k} phi_{k-1,j} r_j)\nphi_kj = phi_{k-1,j} - phi_kk phi_{k-1,k-j}\nBartlett s.e.(r_h) = sqrt((1 + 2 sum_{j<h} r_j^2) / n);   s.e.(phi_kk) = 1 / sqrt(n) beyond the AR order")
R.p("My sample_acf and durbin_levinson functions agree with statsmodels to about 1e-16 (ACF) and 1e-14 (PACF, Levinson-Durbin method). The OLS-regression PACF differs by up to 0.023, as expected from a different estimator. The Bartlett band widens with the lag when autocorrelation is large (temperature level: s.e. 0.025 at lag 1 and 0.199 at lag 60), reflecting greater uncertainty at long lags.")
R.fig("figs/q2_fig3_acf_pacf.png", "Figure 10: Sample ACF (Bartlett bands) and Durbin-Levinson PACF.", 5.8)
R.fig("figs/q2_fig4_theory.png", "Figure 11: Theoretical and simulated ACF and PACF for AR(2), MA(2) and ARMA(1,1).", 5.8)
R.table(pd.DataFrame([("AR(p)", "tails off (exponential or damped waves)", "cuts off after lag p"), ("MA(q)", "cuts off after lag q", "tails off"), ("ARMA(p,q)", "tails off (after lag q)", "tails off (after lag p)")], columns=["process", "ACF", "PACF"]))
R.p("The theory is reproduced: AR(2) with (0.6, 0.25) has PACF 0.80 and 0.25 and then exactly zero; MA(2) with (0.7, 0.4) has ACF 0.594 and 0.242 and then zero; ARMA(1,1) has both functions decaying.")
R.bullets(["Temperature and pressure levels: the ACF decays very slowly (0.73 and 0.76 at lag 30), reflecting season and persistence, so these are not suitable for reading ARMA orders.",
           "Deseasonalised temperature: the ACF (0.72, 0.53, 0.38) decays roughly geometrically and the PACF is 0.72 followed by 0.03 and -0.01. This is an AR(1) pattern at short lags (the slow tail is also consistent with the small long-memory estimate).",
           "Differenced temperature: small negative ACF at lags 1 to 3 and a slowly shrinking PACF, an MA-like pattern.",
           "Differenced pressure: ACF 0.105, -0.274, -0.148 and then near zero, with PACF -0.288 at lag 2. A low-order MA or ARMA model is a reasonable candidate."])

R.h("References and AI-use note")
R.bullets(["Cleveland, R. B., Cleveland, W. S., McRae, J. E. and Terpenning, I. (1990). STL: a seasonal-trend decomposition procedure based on loess. Journal of Official Statistics, 6(1), 3-73.",
           "Bandara, K., Hyndman, R. J. and Bergmeir, C. (2021). MSTL: a seasonal-trend decomposition algorithm for time series with multiple seasonal patterns. arXiv:2107.13462.",
           "Kwiatkowski, D., Phillips, P. C. B., Schmidt, P. and Shin, Y. (1992). Journal of Econometrics, 54, 159-178.",
           "Ng, S. and Perron, P. (2001). Lag length selection and the construction of unit root tests with good size and power. Econometrica, 69, 1519-1554.",
           "Perron, P. (1989). The great crash, the oil price shock, and the unit root hypothesis. Econometrica, 57, 1361-1401.",
           "Geweke, J. and Porter-Hudak, S. (1983). Journal of Time Series Analysis, 4, 221-238.",
           "Hosking, J. R. M. (1981). Fractional differencing. Biometrika, 68, 165-176.",
           "Data: Kaggle datasets johnkiriba/nairobi-weather-data and sumanthvrao/daily-climate-time-series-data."])
R.p("AI use: Claude Code (Anthropic, Claude Sonnet 5.5) wrote the code and a draft of this report. State here what you did yourself, following your course rules, and make sure you can explain the code and results.")
R.save("CAT2_Report.docx"); print("saved CAT2_Report.docx")
