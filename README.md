# PedalCast

Day-ahead bicycle rental forecasting for service planning. Reproduce the four-way comparison with Python 3.12.

```sh
python -m pip install -r requirements.txt
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python forecast.py
python -m unittest discover -s tests
```

[Metrics](web/metrics.json) · [Historical replay](web/replay.csv)

Derived data from H. Fanaee-T, [Bike Sharing](https://doi.org/10.24432/C5W894), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The replay pairs observed hourly rentals with predictions. Code by Mustafa ElSherif under MIT.
