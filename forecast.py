"""Day-ahead, citywide rental demand. Each forecast uses information before midnight."""
from pathlib import Path
import argparse
import hashlib
import io
import json
import math
import urllib.request
import zipfile

import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesRegressor, HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

URL = "https://archive.ics.uci.edu/static/public/275/bike+sharing+dataset.zip"
SHA = "b70182d0d0508e9abbb79306ce5c0cec34869000f8220175ac83d11dbe845401"
DAY = pd.Timedelta(days=1)
ROOT = Path(__file__).resolve().parent
CAL = pd.Timestamp("2012-08-01")
TEST = pd.Timestamp("2012-10-01")


def load(path):
    if path:
        data = Path(path).read_bytes()
    else:
        with urllib.request.urlopen(URL, timeout=45) as response:
            data = response.read(2_000_000)
    if hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError("Unexpected archive checksum")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        f = pd.read_csv(z.open("hour.csv"), usecols=["dteday","hr","cnt","holiday"])
    f.index = pd.to_datetime(f.pop("dteday")) + pd.to_timedelta(f.pop("hr"),unit="h")
    if not f.index.is_unique or not f.index.is_monotonic_increasing:
        raise ValueError("Ambiguous timestamp")
    return f.asfreq("h")


def features(frame):
    idx = frame.index
    x = pd.DataFrame(index=idx)
    x["hour"], x["dow"], x["month"] = idx.hour, idx.dayofweek, idx.month
    x["holiday"] = frame.holiday
    x["working"] = ((idx.dayofweek < 5) & (frame.holiday == 0)).astype(int)
    x["days"] = (idx - idx[0]).days
    for day in [1,2,7,14,21,28]:
        x[f"lag_{day}d"] = frame.cnt.shift(day*24)
    x["week_mean"] = x[["lag_7d","lag_14d","lag_21d","lag_28d"]].mean(axis=1)
    # Attach only completed daily totals. Every target hour in a day gets the same value.
    totals = frame.cnt.resample("D").sum(min_count=1)
    for days in [1,7,28]:
        history = totals.shift(1).rolling(days, min_periods=1).mean()
        x[f"daily_{days}"] = idx.normalize().map(history)
    return x


def metrics(y, pred):
    return {"mae": float(mean_absolute_error(y,pred)), "rmse": float(root_mean_squared_error(y,pred)),
            "wape": float(np.abs(y-pred).sum()/y.sum())}


def models():
    return {
        "ridge": make_pipeline(StandardScaler(), Ridge(alpha=10)),
        "extra_trees": ExtraTreesRegressor(n_estimators=120,min_samples_leaf=3,random_state=17,n_jobs=2),
        "boosting": HistGradientBoostingRegressor(max_iter=160,learning_rate=.065,
                       max_leaf_nodes=23,l2_regularization=3,random_state=17,early_stopping=False)
    }


def predict(x,y,start,stop):
    train = x.index < start
    target = (x.index >= start) & (x.index < stop)
    fill = x[train].median()
    xt, xv = x[train].fillna(fill), x[target].fillna(fill)
    result = pd.DataFrame(index=xv.index)
    result["last_week"] = xv.lag_7d
    for name, model in models().items():
        result[name] = np.maximum(0,model.fit(xt,y[train]).predict(xv))
    return result


def radius(residuals, coverage=.9):
    if len(residuals)==0:
        raise ValueError("Empty calibration set")
    k = min(len(residuals),math.ceil((len(residuals)+1)*coverage))
    return float(np.sort(np.asarray(residuals))[k-1])


def fit(frame):
    x = features(frame)
    keep = (x.index >= frame.index[0]+28*DAY) & frame.cnt.notna()
    x, y = x.loc[keep], frame.cnt.loc[keep]
    folds = []
    for start in pd.date_range('2012-05-01','2012-07-01',freq="MS"):
        val = predict(x,y,start,start+pd.offsets.MonthBegin())
        folds.append({"month": str(start.date())[:7], **{
            k:float(mean_absolute_error(y.loc[val.index],val[k])) for k in val}})
    winner = min([*models(),"last_week"],key=lambda k:np.mean([row[k] for row in folds]))
    # Freeze the model at Aug 1. Only lag features advance during calibration and testing.
    future = predict(x,y,CAL,frame.index[-1]+DAY)
    cal = future.loc[future.index < TEST]
    test = future.loc[future.index >= TEST]
    errors = (y.loc[cal.index]-cal[winner]).abs()
    widths = {h:radius(errors[errors.index.hour==h]) for h in range(24)}
    actual = y.loc[test.index]
    records = pd.DataFrame({"actual":actual.astype(int),"forecast":test[winner],
                            "baseline":test.last_week,"radius":test.index.hour.map(widths)})
    records["lower"] = (records.forecast-records.radius).clip(lower=0)
    records["upper"] = records.forecast+records.radius
    covered = (records.lower<=actual)&(actual<=records.upper)
    report = dict(selected=winner, validation=folds, observed=int(frame.cnt.count()),
                  missing=int(frame.cnt.isna().sum()), train=int((x.index<CAL).sum()),
                  calibration=len(cal),test=len(test),coverage=float(covered.mean()),
                  width=float((records.upper-records.lower).mean()),
                  hourly_coverage={str(h):float(covered[covered.index.hour==h].mean()) for h in range(24)},
                  test_metrics={k:metrics(actual,test[k]) for k in test})
    return report,records.drop(columns="radius")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--archive')
    args=parser.parse_args()
    report,records=fit(load(args.archive))
    out=ROOT/'web'
    (out/'metrics.json').write_text(json.dumps(report,indent=2,allow_nan=False))
    records.index.name='timestamp'
    records.to_csv(out/'replay.csv',date_format='%Y-%m-%dT%H',float_format='%.4f')
    print(json.dumps(report,indent=2))


if __name__ == '__main__':
    main()
