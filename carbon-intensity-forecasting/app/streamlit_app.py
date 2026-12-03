import json
import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import live  # noqa: E402
from src.plot_style import AXIS, GRID, INK, INK_2, MUTED, SERIES, SURFACE  # noqa: E402

UK = "Europe/London"
UNIT = "gCO₂/kWh"
LABELS = {
    "wind_power_proxy": "Forecast wind power", "wind_offshore": "Offshore wind speed", "wind_onshore": "Onshore wind speed",
    "solar_radiation": "Forecast sunshine", "cloud_cover": "Cloud cover", "temperature_demand": "Temperature",
    "y_last": "Latest intensity", "y_mean_3h": "Last 3 hours", "y_mean_24h": "Last 24 hours",
    "y_lag_48h": "Same time 2 days ago", "y_lag_7d": "Same time last week", "y_same_time_mean_2to7d": "Same time, past week average",
    "hour_local": "Time of day", "hour_sin": "Time of day", "hour_cos": "Time of day", "dow": "Day of week",
    "is_weekend": "Weekend", "is_holiday": "Bank holiday", "month": "Month", "doy_sin": "Season", "doy_cos": "Season",
    "step": "Hours ahead", "horizon_h": "Hours ahead",
}

st.set_page_config(page_title="GB Grid Carbon Forecast", page_icon="\U0001F33F", layout="wide")


def label(c):
    if c in LABELS:
        return LABELS[c]
    if c.startswith("share_"):
        return f"Current {c[6:-5].replace('_emb', ' (embedded)')} share"
    if c.startswith("wind_"):
        return f"Wind at {c[5:].replace('_', ' ').title()}"
    if c.startswith("radiation_"):
        return f"Sunshine at {c[10:].title()}"
    return c


def style(fig, height=420):
    fig.update_layout(height=height, plot_bgcolor=SURFACE, paper_bgcolor=SURFACE, font=dict(color=INK_2, size=13),
                      margin=dict(l=10, r=10, t=30, b=10), hovermode="x unified",
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0))
    fig.update_xaxes(gridcolor=GRID, linecolor=AXIS, tickfont=dict(color=MUTED))
    fig.update_yaxes(gridcolor=GRID, linecolor=AXIS, tickfont=dict(color=MUTED), zeroline=False)
    return fig


@st.cache_data(ttl=1800, show_spinner="Fetching the latest grid and weather data...")
def get_forecast(_bucket):
    return live.forecast_with_fallback()


@st.cache_data
def results():
    p = ROOT / "reports" / "phase4_results.json"
    return json.loads(p.read_text()) if p.exists() else None


bucket = pd.Timestamp.now(tz="UTC").floor("30min")
try:
    tab, history, t0, warning = get_forecast(bucket)
except Exception as e:
    st.error(f"Could not fetch live data and no saved forecast exists yet: {e}")
    st.stop()

times = pd.DatetimeIndex(tab["target_time"]).tz_convert(UK)
pred = tab["xgb"].to_numpy()
hist_t = history.index.tz_convert(UK)

st.title("When is GB electricity greenest?")
st.caption(f"48 hour carbon intensity forecast issued {pd.Timestamp(t0).tz_convert(UK):%a %d %b %Y, %H:%M} UK time. "
           "Machine learning (XGBoost) forecast from live National Grid and weather data.")
if warning:
    st.warning(warning)

tab_fc, tab_why, tab_perf, tab_about = st.tabs(["Forecast", "Why this forecast?", "How accurate is it?", "About"])

with tab_fc:
    c1, c2, c3 = st.columns([1, 1, 2])
    hours = c1.slider("Charge or run time (hours)", 1.0, 6.0, 3.0, 0.5)
    mode = c2.selectbox("Window", ["Next 48 hours", "Tonight (18:00 to 07:00)", "Tomorrow daytime (09:00 to 17:00)", "Custom"])
    today = pd.Timestamp(t0).tz_convert(UK).normalize()
    if mode.startswith("Tonight"):
        start, end = today + pd.Timedelta(hours=18), today + pd.Timedelta(days=1, hours=7)
        if end <= times[0]:
            start, end = start + pd.Timedelta(days=1), end + pd.Timedelta(days=1)
    elif mode.startswith("Tomorrow"):
        start, end = today + pd.Timedelta(days=1, hours=9), today + pd.Timedelta(days=1, hours=17)
    elif mode == "Custom":
        rng = c3.select_slider("Allowed window", options=list(times), value=(times[0], times[-1]),
                               format_func=lambda t: f"{t:%a %H:%M}")
        start, end = rng[0], rng[1] + pd.Timedelta(minutes=30)
    else:
        start, end = times[0], times[-1] + pd.Timedelta(minutes=30)
    wins = live.best_windows(times, pred, hours, start, end, top=3)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Latest actual", f"{history.iloc[-1]:.0f} {UNIT}", help=f"Half-hour starting {hist_t[-1]:%H:%M}")
    i_min = int(pred[:48].argmin())
    m2.metric(f"Lowest in next 24 h ({times[i_min]:%a %H:%M})", f"{pred[i_min]:.0f} {UNIT}")
    if wins:
        w = wins[0]
        m3.metric(f"Best {hours:g} h window", f"{w['start'].tz_convert(UK):%a %H:%M} to {w['end'].tz_convert(UK):%H:%M}")
        first = live.best_windows(times, pred, hours, times[0], times[0] + pd.Timedelta(hours=hours, minutes=1), top=1)
        if first:
            saving = (1 - w["mean"] / first[0]["mean"]) * 100
            m4.metric("Cleaner than starting now", f"{max(saving, 0):.0f}%", help="Mean forecast intensity in the best window "
                      "compared with starting the same job straight away.")
    else:
        m3.info("The window is shorter than the run time.")

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=hist_t, y=history.values, name="Actual (last 48 h)", line=dict(color=INK, width=2.5),
                             hovertemplate="%{y:.0f}"))
    fig.add_trace(go.Scatter(x=times, y=pred, name="My forecast (XGBoost)", line=dict(color=SERIES[0], width=2.5),
                             hovertemplate="%{y:.0f}"))
    if tab["neso_forecast"].notna().any():
        fig.add_trace(go.Scatter(x=times, y=tab["neso_forecast"], name="NESO official forecast",
                                 line=dict(color=SERIES[1], width=2, dash="dash"), hovertemplate="%{y:.0f}"))
    for k, w in enumerate(wins):
        fig.add_vrect(x0=w["start"].tz_convert(UK), x1=w["end"].tz_convert(UK), fillcolor=SERIES[2],
                      opacity=0.22 if k == 0 else 0.10, line_width=0,
                      annotation_text="Best" if k == 0 else f"#{k + 1}", annotation_position="top left")
    fig.add_vline(x=pd.Timestamp(t0).tz_convert(UK), line=dict(color=MUTED, width=1, dash="dot"))
    fig.update_yaxes(title=UNIT, rangemode="tozero")
    st.plotly_chart(style(fig), width="stretch")

    if wins:
        st.subheader("Recommended windows")
        st.dataframe(pd.DataFrame([{"Rank": k + 1, "Start": f"{w['start'].tz_convert(UK):%a %d %b %H:%M}",
                                    "End": f"{w['end'].tz_convert(UK):%H:%M}", f"Mean forecast ({UNIT})": w["mean"]}
                                   for k, w in enumerate(wins)]), hide_index=True, width="stretch")

with tab_why:
    st.write("Pick a half-hour to see which inputs pushed my forecast up or down from the model's average, "
             "using SHAP values (each bar is the contribution in " + UNIT + ").")
    t_pick = st.select_slider("Forecast for", options=list(times), value=times[i_min], format_func=lambda t: f"{t:%a %d %b %H:%M}")
    row = tab.index[list(times).index(t_pick)]
    sv, base = live.explain(tab, row)
    grouped = sv.groupby(sv.index.map(label)).sum()
    top = grouped.reindex(grouped.abs().sort_values(ascending=False).index[:10])[::-1]
    colors = [SERIES[0] if v < 0 else SERIES[1] for v in top.values]
    bar = go.Figure(go.Bar(x=top.values, y=top.index, orientation="h", marker_color=colors,
                           hovertemplate="%{y}: %{x:+.1f}<extra></extra>"))
    bar.update_layout(hovermode="closest")
    bar.update_xaxes(title=f"Contribution ({UNIT}); blue lowers, orange raises the forecast")
    a, b = st.columns([2, 1])
    a.plotly_chart(style(bar, 440), width="stretch")
    b.metric("Model average", f"{base:.0f} {UNIT}")
    b.metric("This forecast", f"{tab.loc[row, 'xgb']:.0f} {UNIT}", f"{tab.loc[row, 'xgb'] - base:+.0f} vs average",
             delta_color="inverse")
    b.metric("Forecast wind power", f"{tab.loc[row, 'wind_power_proxy']:.2f}", help="0 = calm, 1 = turbines at rated output")
    b.metric("Forecast sunshine", f"{tab.loc[row, 'solar_radiation']:.0f} W/m²")

with tab_perf:
    r = results()
    if not r:
        st.info("Run the Phase 4 evaluation to show test-year results here.")
    else:
        st.write(f"Tested on a full year the models never saw ({r['test_period'][0]} to {r['test_period'][1]}), "
                 "with forecasts issued at 12:00 UTC using genuine day-ahead weather.")
        names = {"seasonal_naive": "Seasonal naive", "daily_naive": "Daily naive", "sarimax": "SARIMAX", "xgb": "XGBoost",
                 "lstm": "LSTM", "neso_archived": "NESO archived (short-range reference)"}
        ov = pd.DataFrame(r["scores"]["day_ahead"]["overall"]).assign(model=lambda d: d.model.map(names))
        st.dataframe(ov[["model", "MAE", "RMSE", "MAPE"]].rename(columns={"model": "Model", "MAPE": "MAPE (%)"}),
                     hide_index=True, width="stretch")
        bh = pd.DataFrame(r["scores"]["day_ahead"]["by_horizon"])
        order = ["0-6h", "6-12h", "12-24h", "24-36h", "36-48h"]
        fig = go.Figure()
        # same colour per model as on the Forecast tab: XGBoost blue, NESO orange
        colour = {"xgb": SERIES[0], "neso_archived": SERIES[1], "sarimax": SERIES[2], "daily_naive": SERIES[3], "lstm": SERIES[4]}
        for m in ["daily_naive", "sarimax", "xgb", "lstm", "neso_archived"]:
            d = bh[bh.model == m].set_index("horizon").reindex(order)
            fig.add_trace(go.Scatter(x=order, y=d["MAE"], name=names[m], mode="lines+markers",
                                     line=dict(color=colour[m], dash="dash" if m == "neso_archived" else "solid")))
        fig.update_yaxes(title=f"MAE ({UNIT})", rangemode="tozero")
        fig.update_xaxes(title="Hours ahead")
        st.subheader("Error by forecast horizon")
        st.plotly_chart(style(fig, 380), width="stretch")
        ls = r["load_shifting_day_ahead"]["overnight"]
        st.subheader("Does it save carbon?")
        st.write(f"Scheduling a 3 hour overnight EV charge with my forecast cut its carbon intensity by "
                 f"{ls['saving_vs_fixed_pct']['xgb']:.1f}% compared with charging at plug-in "
                 f"(about {ls['kg_co2_saved_per_year_vs_fixed']['xgb']:.0f} kg CO₂ a year for one car), "
                 f"{ls['capture_of_oracle_pct']['xgb']:.0f}% of what perfect foresight would achieve.")
        st.caption("The NESO archived forecast is revised as delivery approaches, so it is shown as a short-range "
                   "reference rather than a like-for-like day-ahead competitor.")

with tab_about:
    st.markdown(
        """
**What this is.** An MSc project that forecasts Great Britain's half-hourly grid carbon intensity up to 48 hours ahead
and explains each forecast. The forecast uses an XGBoost model trained on 2022 to 2026 data with weather forecasts for
12 sites covering the main wind zones, the southern solar belt and the big demand centres.

**Data sources.** Carbon intensity and NESO forecast: Carbon Intensity API (National Energy System Operator).
Generation mix: NESO Data Portal. Weather: Open-Meteo.com (CC BY 4.0). All free and open, no personal data.

**Limitations.** Forecasts are only as good as the weather forecasts behind them; sudden events such as interconnector
or power station outages are not predictable from these inputs. If a live source is down, the last saved forecast is shown.
"""


    )
