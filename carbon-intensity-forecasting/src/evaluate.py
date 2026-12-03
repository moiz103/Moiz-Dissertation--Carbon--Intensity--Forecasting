"""Phase 4b: scores, significance tests, load-shifting simulation and SHAP on the test year."""
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

from src import metrics, plot_style as ps
from src.backtest import FOLDS, MODES, collect
from src.config import REPORTS, ROOT

FIG = REPORTS / "figures"
MODELS = ["seasonal_naive", "daily_naive", "sarimax", "xgb", "lstm"]
LABEL = {"seasonal_naive": "Seasonal naive (1 week)", "daily_naive": "Daily naive (48 h)", "sarimax": "SARIMAX",
         "xgb": "XGBoost", "lstm": "LSTM", "neso_archived": "NESO archived (short-range reference)",
         "oracle": "Perfect foresight", "fixed": "Fixed start"}
UNIT = "gCO₂/kWh"
EV_KWH = 7.4 * 3  # a 7.4 kW home charger running for 3 hours


def scored(tab):
    """Genuine API values where every model produced a forecast."""
    ok = (tab["target_source"] == "api") & tab[MODELS].notna().all(axis=1)
    return tab[ok].assign(neso_archived=tab["neso_forecast"])


def diebold_mariano(err_a, err_b, issue, lag=7):
    """DM test on daily mean absolute errors, Newey-West variance, small-sample correction (HLN)."""
    d = (pd.Series(np.abs(err_a)).groupby(issue).mean() - pd.Series(np.abs(err_b)).groupby(issue).mean()).dropna()
    n, dbar = len(d), d.mean()
    u = d - dbar
    lrv = u.var(ddof=0) + 2 * sum((1 - k / (lag + 1)) * (u[k:].to_numpy() * u[:-k].to_numpy()).mean()
                                  for k in range(1, lag + 1))
    dm = dbar / np.sqrt(lrv / n)
    dm *= np.sqrt((n + 1 - 2 + 1 / n) / n)
    p = 2 * stats.t.sf(abs(dm), df=n - 1)
    return {"mean_diff": round(float(dbar), 3), "dm": round(float(dm), 3), "p": float(p), "days": int(n)}


def score_tables(tabs):
    out = {}
    for m, t in tabs.items():
        ev = scored(t)
        cols = MODELS + ["neso_archived"]
        season = ev["target_time"].dt.month.map(lambda x: "DJF" if x in (12, 1, 2) else "MAM" if x in (3, 4, 5)
                                                 else "JJA" if x in (6, 7, 8) else "SON")
        fold = pd.cut(ev["issue_time"], FOLDS, right=False, labels=[f"Q{i + 1}" for i in range(len(FOLDS) - 1)])
        out[m] = {
            "rows": int(len(ev)), "issues": int(ev.issue_time.nunique()),
            "overall": metrics.overall(ev, cols).round(2).to_dict("records"),
            "by_horizon": metrics.by_horizon(ev, cols).round(2).to_dict("records"),
            "by_season": {s: metrics.overall(g, MODELS).round(2).set_index("model")["MAE"].to_dict()
                          for s, g in ev.groupby(season)},
            "by_fold": {str(q): metrics.overall(g, MODELS).round(2).set_index("model")["MAE"].to_dict()
                        for q, g in ev.groupby(fold, observed=True)},
        }
    return out


def dm_tables(tabs):
    out = {}
    for m, t in tabs.items():
        ev = scored(t)
        err = {c: (ev[c] - ev["y"]).to_numpy() for c in MODELS}
        out[m] = {f"{a}_vs_{b}": diebold_mariano(err[a], err[b], ev["issue_time"].to_numpy())
                  for a, b in [("xgb", "lstm"), ("xgb", "sarimax"), ("lstm", "sarimax"), ("xgb", "daily_naive"),
                               ("lstm", "daily_naive"), ("sarimax", "daily_naive")]}
    out["xgb_short_range_vs_day_ahead"] = _mode_dm(tabs, "xgb")
    out["lstm_short_range_vs_day_ahead"] = _mode_dm(tabs, "lstm")
    return out


def _mode_dm(tabs, model):
    key = ["issue_time", "target_time"]
    a, b = scored(tabs["short_range"]), scored(tabs["day_ahead"])
    j = a[key + ["y", model]].merge(b[key + [model]], on=key, suffixes=("_sr", "_da"))
    return diebold_mariano((j[f"{model}_sr"] - j["y"]).to_numpy(), (j[f"{model}_da"] - j["y"]).to_numpy(),
                           j["issue_time"].to_numpy())


def simulate(tab, plans=None):
    """Schedule a 3 hour charge inside a window using each forecast; score with the actual intensity."""
    plans = plans or {"overnight": (0, 18, 1, 7), "daytime": (1, 9, 1, 17)}
    cols = MODELS + ["neso_archived"]
    t = tab.assign(neso_archived=tab["neso_forecast"])
    local = t["target_time"].dt.tz_convert("Europe/London")
    issue_day = t["issue_time"].dt.tz_convert("Europe/London").dt.normalize()
    rows = []
    for name, (d0, h0, d1, h1) in plans.items():
        start = issue_day + pd.to_timedelta(d0, "D") + pd.to_timedelta(h0, "h")
        end = issue_day + pd.to_timedelta(d1, "D") + pd.to_timedelta(h1, "h")
        w = t[(local >= start) & (local < end)]
        for iss, g in w.groupby("issue_time"):
            g = g.sort_values("target_time")
            if len(g) < 12 or g[cols + ["y"]].isna().any().any():
                continue
            roll = g[cols + ["y"]].rolling(6).mean().iloc[5:]
            actual = roll["y"].to_numpy()
            rec = {"plan": name, "issue_time": iss, "fixed": actual[0], "oracle": actual.min()}
            for c in cols:
                rec[c] = actual[int(np.argmin(roll[c].to_numpy()))]
            rows.append(rec)
    res = pd.DataFrame(rows)
    summary = {}
    for plan, g in res.groupby("plan"):
        strat = ["fixed", "oracle"] + cols
        mean = g[strat].mean()
        gap = mean["fixed"] - mean["oracle"]
        summary[plan] = {
            "days": int(len(g)),
            "mean_intensity": mean.round(2).to_dict(),
            "saving_vs_fixed_pct": ((1 - mean / mean["fixed"]) * 100).round(2).to_dict(),
            "capture_of_oracle_pct": ((mean["fixed"] - mean) / gap * 100).round(1).to_dict(),
            "kg_co2_saved_per_year_vs_fixed": ((mean["fixed"] - mean) * EV_KWH * 365 / 1000).round(1).to_dict(),
        }
    return res, summary


def shap_analysis(tab):
    import shap
    import xgboost

    from src.models.xgb import feature_cols
    model = xgboost.XGBRegressor()
    model.load_model(ROOT / "models" / "xgb_fold3.json")
    rows = tab[tab.issue_time >= FOLDS[3]].reset_index(drop=True)
    cols = feature_cols(rows.drop(columns=MODELS, errors="ignore"))
    X = rows[cols]
    sv = shap.TreeExplainer(model).shap_values(X)
    imp = pd.Series(np.abs(sv).mean(0), index=cols).sort_values(ascending=False)

    groups = {"Recent intensity": [c for c in cols if c.startswith("y_")],
              "Fuel mix at issue": [c for c in cols if c.startswith("share_")],
              "Wind forecast": [c for c in cols if c.startswith("wind")],
              "Solar and cloud forecast": [c for c in cols if c.startswith(("solar", "radiation", "cloud"))],
              "Temperature forecast": ["temperature_demand"],
              "Calendar and horizon": [c for c in cols if c in ("step", "horizon_h", "hour_local", "hour_sin", "hour_cos", "dow",
                                                                "is_weekend", "is_holiday", "month", "doy_sin", "doy_cos")]}
    absv = pd.DataFrame(np.abs(sv), columns=cols)
    bins = pd.cut(rows["horizon_h"], metrics.HORIZON_BINS)
    by_h = pd.DataFrame({g: absv[c].sum(axis=1) for g, c in groups.items()}).groupby(bins, observed=True).mean()
    by_h = by_h.div(by_h.sum(axis=1), axis=0) * 100

    s = pd.DataFrame(sv, columns=cols)
    checks = {
        "corr_wind_power_proxy_vs_its_shap": round(float(np.corrcoef(X["wind_power_proxy"], s["wind_power_proxy"])[0, 1]), 3),
        "corr_y_last_vs_its_shap": round(float(np.corrcoef(X["y_last"], s["y_last"])[0, 1]), 3),
        "corr_solar_radiation_vs_its_shap": round(float(np.corrcoef(X["solar_radiation"], s["solar_radiation"])[0, 1]), 3),
    }
    _shap_figures(sv, X, imp, by_h, model, rows, cols)
    return {"rows_explained": int(len(rows)), "top_features": imp.head(15).round(3).to_dict(),
            "share_by_horizon_pct": {str(k): v for k, v in by_h.round(1).to_dict("index").items()},
            "plausibility": checks}


def _shap_figures(sv, X, imp, by_h, model, rows, cols):
    import shap
    top = imp.head(15)[::-1]
    fig, ax = plt.subplots(figsize=(8, 5.5))
    ax.barh(top.index, top.values, color=ps.SERIES[0], height=0.65)
    ax.set(title="Mean absolute SHAP value, XGBoost (Q4 test fold)", xlabel=f"Mean |SHAP| ({UNIT})")
    ax.grid(axis="y", visible=False)
    ps.save(fig, FIG / "15_shap_importance.png")

    plt.figure()
    shap.summary_plot(sv, X, max_display=15, show=False, plot_size=(9, 6))
    plt.title("SHAP summary, XGBoost (Q4 test fold)", loc="left", fontweight="bold")
    plt.savefig(FIG / "16_shap_beeswarm.png", dpi=200, bbox_inches="tight")
    plt.close("all")

    fig, ax = plt.subplots(figsize=(8, 4.5))
    j = list(cols).index("wind_power_proxy")
    ax.scatter(X["wind_power_proxy"], sv[:, j], s=4, alpha=0.3, color=ps.SERIES[0], linewidths=0)
    ax.axhline(0, color=ps.AXIS, lw=0.8)
    ax.set(title="Effect of forecast wind power on the XGBoost forecast", xlabel="Wind power proxy (0 = calm, 1 = rated output)",
           ylabel=f"SHAP value ({UNIT})")
    ps.save(fig, FIG / "17_shap_wind_dependence.png")

    fig, ax = plt.subplots(figsize=(9, 4.5))
    x = np.arange(len(by_h))
    for i, g in enumerate(by_h.columns):
        ax.plot(x, by_h[g], marker="o", label=g, color=ps.SERIES[i])
    ax.set_xticks(x, [f"{int(b.left)} to {int(b.right)} h" for b in by_h.index])
    ax.set(title="Where the XGBoost forecast gets its information, by horizon", ylabel="Share of total |SHAP| (%)", ylim=(0, None))
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1))
    ps.save(fig, FIG / "18_shap_groups_by_horizon.png")

    expl = shap.TreeExplainer(model)(X)
    i = int(np.argmax(rows["horizon_h"].eq(24) & rows["wind_power_proxy"].gt(0.7)))
    plt.figure()
    shap.plots.waterfall(expl[i], max_display=12, show=False)
    plt.title(f"Why one forecast is low: issued {rows.issue_time[i]:%d %b %Y %H:%M} UTC, 24 h ahead",
              loc="left", fontweight="bold", fontsize=11, pad=28)
    plt.savefig(FIG / "19_shap_waterfall_example.png", dpi=200, bbox_inches="tight")
    plt.close("all")


def figures(tabs, res_sim):
    da = scored(tabs["day_ahead"])
    cols = MODELS + ["neso_archived"]
    h = da["horizon_h"].round().clip(lower=1)
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for i, c in enumerate(cols):
        mae = (da[c] - da["y"]).abs().groupby(h).mean()
        ax.plot(mae.index, mae.values, label=LABEL[c], color=ps.SERIES[i], linestyle="--" if c == "neso_archived" else "-")
    ax.set(title="Test-year MAE by horizon, genuine day-ahead weather", xlabel="Hours ahead",
           ylabel=f"MAE ({UNIT})", xlim=(0, 48), ylim=(0, None))
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1))
    ps.save(fig, FIG / "10_test_mae_by_horizon.png")

    key = ["issue_time", "target_time"]
    sr = scored(tabs["short_range"])[key + ["y"] + MODELS[2:]]
    j = sr.merge(da[key + MODELS[2:]], on=key, suffixes=("_sr", "_da"))
    fig, ax = plt.subplots(figsize=(7, 4))
    x = np.arange(3)
    for i, (suf, lab) in enumerate([("_sr", "Short-range weather"), ("_da", "Day-ahead weather")]):
        v = [(j[m + suf] - j["y"]).abs().mean() for m in MODELS[2:]]
        b = ax.bar(x + (i - 0.5) * 0.38, v, width=0.36, label=lab, color=ps.SERIES[i])
        ax.bar_label(b, fmt="%.1f", padding=2, color=ps.INK_2, fontsize=9)
    ax.set_xticks(x, [LABEL[m] for m in MODELS[2:]])
    ax.set(title="Cost of using real day-ahead weather (test year)", ylabel=f"MAE ({UNIT})")
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper right")
    ps.save(fig, FIG / "11_short_range_vs_day_ahead.png")

    fold = pd.cut(da["issue_time"], FOLDS, right=False, labels=["Q1 Oct to Jan", "Q2 Jan to Apr", "Q3 Apr to Jul", "Q4 Jul to Oct"])
    by_f = pd.DataFrame({m: (da[m] - da["y"]).abs().groupby(fold, observed=True).mean() for m in MODELS})
    fig, ax = plt.subplots(figsize=(8, 4))
    for i, m in enumerate(MODELS):
        ax.plot(by_f.index.astype(str), by_f[m], marker="o", label=LABEL[m], color=ps.SERIES[i])
    ax.set(title="Test-year MAE by quarterly fold (day-ahead weather)", ylabel=f"MAE ({UNIT})", ylim=(0, None))
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1))
    ps.save(fig, FIG / "12_test_mae_by_fold.png")

    ex = tabs["day_ahead"]
    iss = ex.loc[ex.issue_time >= pd.Timestamp("2026-02-01", tz="UTC"), "issue_time"].iloc[0]
    g = ex[ex.issue_time == iss].sort_values("target_time")
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.plot(g["target_time"], g["y"], color=ps.INK, lw=2.4, label="Actual")
    for i, m in enumerate(["sarimax", "xgb", "lstm"]):
        ax.plot(g["target_time"], g[m], color=ps.SERIES[i + 2], label=LABEL[m])
    ax.set(title=f"Example 48 h forecast issued {iss:%d %b %Y %H:%M} UTC", ylabel=UNIT)
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1))
    fig.autofmt_xdate()
    ps.save(fig, FIG / "13_example_forecast.png")

    strat = ["fixed", "daily_naive", "sarimax", "xgb", "lstm", "neso_archived", "oracle"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    for ax, (plan, g) in zip(axes, res_sim.groupby("plan")):
        v = g[strat].mean()
        b = ax.bar(range(len(strat)), v.values, color=[ps.MUTED] + [ps.SERIES[0]] * 4 + [ps.SERIES[1], ps.SERIES[2]], width=0.7)
        ax.bar_label(b, fmt="%.0f", padding=2, color=ps.INK_2, fontsize=9)
        ax.set_xticks(range(len(strat)), [LABEL[s].split(" (")[0] for s in strat], rotation=35, ha="right")
        ax.set_title(f"{plan.capitalize()} charging window", fontsize=11)
        ax.grid(axis="x", visible=False)
    axes[0].set_ylabel(f"Mean intensity while charging ({UNIT})")
    fig.suptitle("Carbon intensity of a 3 hour EV charge scheduled with each forecast (test year)",
                 x=0.06, ha="left", fontweight="bold", fontsize=12, color=ps.INK)
    fig.tight_layout()
    ps.save(fig, FIG / "14_load_shifting.png")


def run():
    ps.apply()
    tabs = {m: collect(m) for m in MODES}
    res = {"test_period": [str(FOLDS[0].date()), str(FOLDS[-1].date())], "scores": score_tables(tabs),
           "diebold_mariano": dm_tables(tabs)}
    sim_rows, res["load_shifting_day_ahead"] = simulate(tabs["day_ahead"])
    _, res["load_shifting_short_range"] = simulate(tabs["short_range"])
    figures(tabs, sim_rows)
    res["shap"] = shap_analysis(tabs["day_ahead"])
    (REPORTS / "phase4_results.json").write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")
    for m in MODES:
        print(m, pd.DataFrame(res["scores"][m]["overall"]).to_string(index=False), sep="\n")
    print(json.dumps(res["diebold_mariano"], indent=1))
    print(json.dumps(res["load_shifting_day_ahead"], indent=1))
    print(json.dumps(res["shap"], indent=1))


if __name__ == "__main__":
    run()
