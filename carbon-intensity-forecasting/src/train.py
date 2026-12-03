"""Phase 3: fit every model on the training period and score it on the validation year.

Run one step at a time, e.g. `python -m src.train xgb`, or `python -m src.train all`.
Validation predictions are cached in data/predictions/val_<model>.parquet.
"""
import json
import pickle
import sys
import time

import matplotlib.pyplot as plt
import pandas as pd

from src import metrics, plot_style as ps, split
from src.config import DATA, PROCESSED, REPORTS, ROOT
from src.features import build_table
from src.models import naive, sarimax, xgb

PRED = DATA / "predictions"
MODELS = ROOT / "models"
TRAIN_ISSUE_HOURS = (0, 6, 12, 18)
PRED.mkdir(exist_ok=True)
MODELS.mkdir(exist_ok=True)


def load():
    df = pd.read_parquet(PROCESSED / "dataset.parquet")
    tabs = []
    for h in TRAIN_ISSUE_HOURS:
        f = PROCESSED / f"features_short_range_h{h:02d}.parquet"
        if not f.exists():
            build_table(df, "short_range", issue_hour=h).to_parquet(f)
        tabs.append(pd.read_parquet(f))
    tab = split.assign(pd.concat(tabs, ignore_index=True))
    # extra issue hours only add training samples; validation and test use the 12:00 issue
    noon = tab["issue_time"].dt.hour == 12
    train = tab[tab.split == "train"]
    val = tab[(tab.split == "val") & noon].reset_index(drop=True)
    return df, train, val


def save_pred(name, val, p, extra=None):
    out = val[["issue_time", "target_time", "horizon_h"]].assign(pred=p)
    out.to_parquet(PRED / f"val_{name}.parquet")
    if extra:
        (REPORTS / f"phase3_{name}.json").write_text(json.dumps(extra, indent=2), encoding="utf-8")


def step_naive(df, train, val):
    save_pred("seasonal_naive", val, naive.seasonal_naive(val))
    save_pred("daily_naive", val, naive.daily_naive(val))


def step_sarimax(df, train, val):
    t = time.time()
    X_all = sarimax.exog_history(df)
    end = split.VAL_START
    y_fit = df["target"][df.index < end].iloc[-sarimax.WINDOW:]
    best, aic_table = sarimax.select_order(y_fit.to_numpy(), X_all.loc[y_fit.index].to_numpy())
    p = sarimax.predict_table(best, df, val, X_all)
    save_pred("sarimax", val, p, {"selected_order": str(best.order), "aic_grid": aic_table,
                                  "fit_window_half_hours": sarimax.WINDOW, "minutes": round((time.time() - t) / 60, 1)})
    with open(MODELS / "sarimax.pkl", "wb") as f:
        pickle.dump({"order": best.order, "params": best.res.params}, f)


def step_xgb(df, train, val, n_trials=12):
    t = time.time()
    cols = xgb.feature_cols(train)
    log = MODELS / "xgb_trials.json"
    trials = json.loads(log.read_text()) if log.exists() else []
    for i, params in enumerate(xgb.search_space(n_trials)):
        if i < len(trials):
            continue
        m = xgb.fit(train, val, params, cols)
        trials.append({**params, "best_iteration": int(m.best_iteration), "val_mae": round(float(m.best_score), 3)})
        log.write_text(json.dumps(trials, indent=2))
        print(f"  trial {i + 1}/{n_trials}: MAE {m.best_score:.2f} at {m.best_iteration} trees {params}", flush=True)
    best = min(trials, key=lambda r: r["val_mae"])
    params = {k: best[k] for k in best if k not in ("best_iteration", "val_mae")}
    model = xgb.fit(train, val, params, cols)
    model.save_model(MODELS / "xgb.json")
    save_pred("xgb", val, model.predict(val[cols]),
              {"best_params": params, "best_iteration": int(model.best_iteration), "features": cols,
               "trials": trials, "minutes_this_run": round((time.time() - t) / 60, 1)})


def step_lstm(df, train, val):
    from src.models import lstm
    t = time.time()
    hist = lstm.history_frame(df)
    model = lstm.Seq2Seq().fit(train, val, hist)
    p = model.predict(val, hist).reindex(val.index).to_numpy()
    model.model.save(MODELS / "lstm.keras")
    with open(MODELS / "lstm_scalers.pkl", "wb") as f:
        pickle.dump({"enc": model.s_enc, "dec": model.s_dec, "y_mu": model.y_mu, "y_sd": model.y_sd}, f)
    h = model.history.history
    save_pred("lstm", val, p, {"epochs_run": len(h["loss"]), "best_val_loss_scaled": round(min(h["val_loss"]), 4),
                               "train_samples": int(train.issue_time.nunique()), "minutes": round((time.time() - t) / 60, 1)})


def step_report(df, train, val):
    ps.apply()
    names = ["seasonal_naive", "daily_naive", "sarimax", "xgb", "lstm"]
    for n in names:
        f = PRED / f"val_{n}.parquet"
        if f.exists():
            val[n] = pd.read_parquet(f)["pred"].to_numpy()
    names = [n for n in names if n in val]
    # every model is scored on the same rows: genuine API values where all models produced a forecast
    ev = val[(val["target_source"] == "api") & val[names].notna().all(axis=1)].copy()
    ev["neso_archived"] = ev["neso_forecast"]
    cols = names + ["neso_archived"]
    ov = metrics.overall(ev, cols).round(2)
    bh = metrics.by_horizon(ev, cols).round(2)
    res = {"validation_period": [str(val.issue_time.min()), str(val.issue_time.max())],
           "train_issues": int(train.issue_time.nunique()), "val_issues": int(val.issue_time.nunique()),
           "overall": ov.to_dict("records"), "by_horizon": bh.to_dict("records")}
    (REPORTS / "phase3_validation.json").write_text(json.dumps(res, indent=2), encoding="utf-8")

    labels = {"seasonal_naive": "Seasonal naive (1 week)", "daily_naive": "Daily naive (48 h)", "sarimax": "SARIMAX",
              "xgb": "XGBoost", "lstm": "LSTM", "neso_archived": "NESO archived (short-range reference)"}
    ev["h"] = ev["horizon_h"].round().clip(lower=1)
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for i, c in enumerate(cols):
        mae = (ev[c] - ev["y"]).abs().groupby(ev["h"]).mean()
        ax.plot(mae.index, mae.values, label=labels[c], color=ps.SERIES[i],
                linestyle="--" if c == "neso_archived" else "-")
    ax.set(title="Validation MAE by forecast horizon", xlabel="Hours ahead", ylabel="MAE (gCO₂/kWh)", xlim=(0, 48), ylim=(0, None))
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1))
    ps.save(fig, REPORTS / "figures" / "09_validation_mae_by_horizon.png")
    print(ov.to_string(index=False))
    print(bh.pivot(index="model", columns="horizon", values="MAE").to_string())


STEPS = {"naive": step_naive, "sarimax": step_sarimax, "xgb": step_xgb, "lstm": step_lstm, "report": step_report}

if __name__ == "__main__":
    wanted = sys.argv[1:] or ["all"]
    data = load()
    print(f"train rows {len(data[1]):,} ({data[1].issue_time.nunique():,} issues), val rows {len(data[2]):,}")
    for s in (STEPS if wanted == ["all"] else wanted):
        print(f"== {s}")
        STEPS[s](*data)
