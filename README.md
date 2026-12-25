# PedalCast

[Open demo](https://mustafa-elsherif.github.io/PedalCast/) · [Paid integration](SERVICES.md) · [Releases](https://github.com/Mustafa-elsherif/PedalCast/releases) · [Tests](https://github.com/Mustafa-elsherif/PedalCast/actions)

Forecast citywide bicycle rentals by hour. Change the service threshold and inspect missed peaks on a historical replay of Washington, DC. The interface uses precomputed forecasts and keeps all scenario settings in the browser.

![Day-ahead forecast error](docs/results.svg)

## How it works

![How it works. Hourly rentals: Washington, DC, with calendar and weather. Rolling validation: Always learn from the past, test on what follows. Extra Trees: Compared with last week, Ridge and boosting. Range: Nominal 90%, which held 87.36% of hours. Threshold: Peaks above capacity, and those that were missed.](docs/diagrams/how-it-works.webp)

## How much did the model help?

![Error against repeating last week. Mean absolute error in rentals per hour. Shorter is better.](docs/diagrams/results.webp)

| Model | MAE ↓ | RMSE ↓ | WAPE ↓ |
| --- | ---: | ---: | ---: |
| Previous week | 72.05 | 119.63 | 32.87% |
| Ridge | 52.89 | 89.95 | 24.13% |
| Extra Trees | **52.30** | **86.36** | **23.86%** |
| Histogram gradient boosting | 54.07 | 90.30 | 24.67% |

Extra Trees reduced MAE by 27.4% over the weekly baseline on 2,168 observed test hours. Its advantage over Ridge is small. The nominal 90% interval covered 87.36% overall and only 75.56% at 08:00. Morning peaks deserve additional review.

## Evaluation design

- The 17,379 source hours have 165 missing grid entries. Reindex before generating lags, exclude absent targets and impute predictors using training medians. The weekly baseline uses that fallback when its lag is unavailable.
- At midnight, calendar fields and lagged rentals through the previous day are available. Observed future weather, membership counts and future demand never enter the features. Tests modify a complete target day and check that its inputs stay unchanged.
- Compare each method in expanding-window backtests for May, June and July 2012. Choose the smallest mean validation MAE, then freeze the estimator trained on 13,129 hours before August. Lag features advance each day.
- Reserve August and September for hour-specific absolute residual quantiles. Replay October through December. Temporal dependence and changing demand prevent a guaranteed coverage rate.

Citywide counts cannot establish unmet need or neighborhood equity. This historical benchmark does not measure effects on riders. A deployment would need current local records and station-level validation.

## Reproduce with Python 3.12 and Node.js 24

```sh
python -m pip install -r requirements.txt
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python forecast.py
python -m unittest discover -s tests
node --test
python -m http.server 8080 --directory web --bind 127.0.0.1
```

[Metrics](web/metrics.json) · [Historical replay](web/replay.csv)

Derived data from H. Fanaee-T, [Bike Sharing](https://doi.org/10.24432/C5W894), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The replay pairs observed hourly rentals with predictions. Code by Mustafa ElSherif under MIT.

## Browser checks

CI runs the main interaction at 390 × 844 and 1366 × 900 before deployment. To reproduce locally, install Playwright 1.56.0 and Google Chrome, then run `python tests/browser_smoke.py`. Set `CHROME_BIN` if Chrome is outside your PATH.
