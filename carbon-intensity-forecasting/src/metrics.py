import numpy as np
import pandas as pd

HORIZON_BINS = [0, 6, 12, 24, 36, 48]


def scores(y, p):
    y, p = np.asarray(y, float), np.asarray(p, float)
    ok = ~(np.isnan(y) | np.isnan(p))
    y, p = y[ok], p[ok]
    e = p - y
    return {"MAE": float(np.mean(np.abs(e))), "RMSE": float(np.sqrt(np.mean(e ** 2))),
            "MAPE": float(np.mean(np.abs(e) / y) * 100), "n": int(ok.sum())}


def by_horizon(tab, pred_cols):
    bins = pd.cut(tab["horizon_h"], HORIZON_BINS, labels=[f"{a}-{b}h" for a, b in zip(HORIZON_BINS, HORIZON_BINS[1:])])
    rows = []
    for name, g in tab.groupby(bins, observed=True):
        for c in pred_cols:
            rows.append({"horizon": str(name), "model": c, **scores(g["y"], g[c])})
    return pd.DataFrame(rows)


def overall(tab, pred_cols):
    return pd.DataFrame([{"model": c, **scores(tab["y"], tab[c])} for c in pred_cols])
