"""Sequence-to-sequence LSTM: the encoder reads recent history, the decoder reads the known future
covariates (weather forecasts and calendar) and emits all 96 half-hours at once."""
import os

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import numpy as np
import pandas as pd
import tensorflow as tf
from tensorflow import keras

from src.features import STEPS, calendar, weather_block

LOOKBACK = 4 * 48
ENC_WEATHER = ["wind_power_proxy", "wind_offshore", "solar_radiation", "temperature_demand"]
DEC_COLS = ["wind_power_proxy", "wind_offshore", "wind_onshore", "solar_radiation", "cloud_cover",
            "temperature_demand", "hour_sin", "hour_cos", "doy_sin", "doy_cos", "is_weekend", "is_holiday", "horizon_h"]


def history_frame(df):
    cal = calendar(df.index)[["hour_sin", "hour_cos", "is_weekend"]]
    return pd.concat([df[["target"]], weather_block(df, "wx_")[ENC_WEATHER], cal], axis=1)


class Scaler:
    def fit(self, a):
        flat = a.reshape(-1, a.shape[-1])
        self.mu, self.sd = np.nanmean(flat, 0), np.nanstd(flat, 0) + 1e-6
        return self

    def __call__(self, a):
        return np.nan_to_num((a - self.mu) / self.sd)


def complete(tab):
    """Issues next to a split boundary lose their last steps to purging; the network needs whole days."""
    full = tab.groupby("issue_time")["step"].transform("size") == STEPS
    return tab[full].sort_values(["issue_time", "step"])


def arrays(tab, hist):
    """Encoder windows, decoder covariates and targets, one sample per issue time."""
    tab = complete(tab)
    issues = pd.DatetimeIndex(tab["issue_time"].unique())
    n = len(issues)
    dec = tab[DEC_COLS].to_numpy(np.float32).reshape(n, STEPS, len(DEC_COLS))
    y = tab["y"].to_numpy(np.float32).reshape(n, STEPS)
    h = hist.to_numpy(np.float32)
    pos = hist.index.get_indexer(issues)
    idx = pos[:, None] + np.arange(-LOOKBACK, 0)[None, :]
    enc = h[idx]
    return enc, dec, y, issues


def build(n_enc, n_dec, units=64):
    enc_in = keras.Input((LOOKBACK, n_enc))
    dec_in = keras.Input((STEPS, n_dec))
    _, h, c = keras.layers.LSTM(units, return_state=True)(enc_in)
    x = keras.layers.LSTM(units, return_sequences=True)(dec_in, initial_state=[h, c])
    x = keras.layers.Dense(32, activation="relu")(x)
    out = keras.layers.Dense(1)(x)
    model = keras.Model([enc_in, dec_in], keras.layers.Reshape((STEPS,))(out))
    model.compile(optimizer=keras.optimizers.Adam(1e-3), loss="mae")
    return model


class Seq2Seq:
    def __init__(self, units=64, seed=42):
        self.units, self.seed = units, seed

    def fit(self, train, val, hist, epochs=60, batch=64):
        """With val, stop early on it; without val (backtest refits), run a fixed number of epochs."""
        keras.utils.set_random_seed(self.seed)
        enc, dec, y, _ = arrays(train, hist)
        self.s_enc, self.s_dec = Scaler().fit(enc), Scaler().fit(dec)
        self.y_mu, self.y_sd = float(np.nanmean(y)), float(np.nanstd(y))
        self.model = build(enc.shape[-1], dec.shape[-1], self.units)
        kw = {}
        if val is not None:
            venc, vdec, vy, _ = arrays(val, hist)
            kw = {"validation_data": ([self.s_enc(venc), self.s_dec(vdec)], (vy - self.y_mu) / self.y_sd),
                  "callbacks": [keras.callbacks.EarlyStopping(patience=8, restore_best_weights=True)]}
        self.history = self.model.fit([self.s_enc(enc), self.s_dec(dec)], (y - self.y_mu) / self.y_sd,
                                      epochs=epochs, batch_size=batch, verbose=0, **kw)
        return self

    def predict(self, tab, hist):
        tab = complete(tab)
        enc, dec, _, _ = arrays(tab, hist)
        p = self.model.predict([self.s_enc(enc), self.s_dec(dec)], verbose=0) * self.y_sd + self.y_mu
        return pd.Series(p.reshape(-1), index=tab.index)
