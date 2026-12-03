"""Phase 4a: rolling-origin backtest on the untouched test year.

Before each quarterly fold every model is refitted on all data before the fold, with the
hyperparameters fixed in Phase 3, and then forecasts the fold with short-range and with
genuine day-ahead weather. Fold predictions are cached, so the run can be resumed.

    python -m src.backtest            all models
    python -m src.backtest xgb lstm   selected models
"""
import json
import pickle
import sys
import time

import pandas as pd

from src import split
from src.config import DATA, PROCESSED, ROOT
from src.features import build_table
from src.models import naive, sarimax, xgb
from src.train import TRAIN_ISSUE_HOURS

PRED = DATA / "predictions" / "test"
PRED.mkdir(parents=True, exist_ok=True)
FOLDS = [pd.Timestamp(d, tz="UTC") for d in ("2025-10-16", "2026-01-16", "2026-04-16", "2026-07-16", "2026-10-16")]
MODES = ("short_range", "day_ahead")
XGB_TREES = 526
LSTM_EPOCHS = 11


def load():
    df = pd.read_parquet(PROCESSED / "dataset.parquet")
    hist_tabs = [pd.read_parquet(PROCESSED / f"features_short_range_h{h:02d}.parquet") for h in TRAIN_ISSUE_HOURS]
    pool = pd.concat(hist_tabs, ignore_index=True)
    test = {}
    for m in MODES:
        t = pd.read_parquet(PROCESSED / f"features_{m}.parquet")
        test[m] = t[t.issue_time >= FOLDS[0]].reset_index(drop=True)
    return df, pool, test


def fold_data(pool, test, k):
    start, end = FOLDS[k], FOLDS[k + 1]
    train = pool[(pool.issue_time < start) & (pool.target_time < start)]
    fold = {m: t[(t.issue_time >= start) & (t.issue_time < end)].reset_index(drop=True) for m, t in test.items()}
    return train, fold


def _save(name, mode, k, rows, p):
    rows[["issue_time", "target_time", "horizon_h"]].assign(pred=p).to_parquet(PRED / f"{name}_{mode}_f{k}.parquet")


def _done(name, k):
    return all((PRED / f"{name}_{m}_f{k}.parquet").exists() for m in MODES)


def run_naive(df, train, fold, k):
    for m, rows in fold.items():
        _save("seasonal_naive", m, k, rows, naive.seasonal_naive(rows))
        _save("daily_naive", m, k, rows, naive.daily_naive(rows))


def run_sarimax(df, train, fold, k):
    with open(ROOT / "models" / "sarimax.pkl", "rb") as f:
        order = pickle.load(f)["order"]
    X_all = sarimax.exog_history(df)
    y_fit = df["target"][df.index < FOLDS[k]].iloc[-sarimax.WINDOW:]
    model = sarimax.HarmonicArima(order).fit(y_fit.to_numpy(), X_all.loc[y_fit.index].to_numpy())
    for m, rows in fold.items():
        _save("sarimax", m, k, rows, sarimax.predict_table(model, df, rows, X_all))


def run_xgb(df, train, fold, k):
    params = json.loads((ROOT / "reports" / "phase3_xgb.json").read_text())["best_params"]
    cols = xgb.feature_cols(train)
    model = xgb.fit_fixed(train, params, cols, XGB_TREES)
    model.save_model(ROOT / "models" / f"xgb_fold{k}.json")
    for m, rows in fold.items():
        _save("xgb", m, k, rows, model.predict(rows[cols]))


def run_lstm(df, train, fold, k):
    from src.models import lstm
    hist = lstm.history_frame(df)
    model = lstm.Seq2Seq().fit(train, None, hist, epochs=LSTM_EPOCHS)
    for m, rows in fold.items():
        _save("lstm", m, k, rows, model.predict(rows, hist).reindex(rows.index).to_numpy())


RUNNERS = {"naive": run_naive, "sarimax": run_sarimax, "xgb": run_xgb, "lstm": run_lstm}
CHECK = {"naive": "daily_naive", "sarimax": "sarimax", "xgb": "xgb", "lstm": "lstm"}


def collect(mode):
    """All cached fold predictions for one weather mode, side by side with the actuals."""
    test = pd.read_parquet(PROCESSED / f"features_{mode}.parquet")
    test = test[(test.issue_time >= FOLDS[0]) & (test.issue_time < FOLDS[-1])].reset_index(drop=True)
    key = ["issue_time", "target_time"]
    for name in ["seasonal_naive", "daily_naive", "sarimax", "xgb", "lstm"]:
        files = sorted(PRED.glob(f"{name}_{mode}_f*.parquet"))
        if files:
            p = pd.concat([pd.read_parquet(f) for f in files])[key + ["pred"]].rename(columns={"pred": name})
            test = test.merge(p, on=key, how="left")
    return test


if __name__ == "__main__":
    wanted = sys.argv[1:] or list(RUNNERS)
    df, pool, test = load()
    for k in range(len(FOLDS) - 1):
        train, fold = fold_data(pool, test, k)
        for name in wanted:
            if _done(CHECK[name], k):
                continue
            t = time.time()
            RUNNERS[name](df, train, fold, k)
            print(f"fold {k} ({FOLDS[k]:%Y-%m-%d}) {name}: train issues {train.issue_time.nunique():,}, "
                  f"{(time.time() - t) / 60:.1f} min", flush=True)
