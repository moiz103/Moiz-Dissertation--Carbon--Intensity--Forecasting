import numpy as np
import xgboost as xgb

ID_COLS = ["issue_time", "target_time", "y", "target_source", "neso_forecast", "split"]


def feature_cols(tab):
    return [c for c in tab.columns if c not in ID_COLS]


def search_space(n, seed=0):
    rng = np.random.default_rng(seed)
    for _ in range(n):
        yield {
            "max_depth": int(rng.choice([4, 6, 8, 10])),
            "min_child_weight": float(rng.choice([1, 5, 20, 50])),
            "subsample": float(rng.choice([0.6, 0.8, 1.0])),
            "colsample_bytree": float(rng.choice([0.5, 0.7, 0.9])),
            "reg_lambda": float(rng.choice([0.1, 1, 10])),
            "learning_rate": 0.05,
        }


def fit(train, val, params, cols, rounds=3000, seed=42):
    model = xgb.XGBRegressor(n_estimators=rounds, tree_method="hist", objective="reg:squarederror",
                             eval_metric="mae", early_stopping_rounds=100, random_state=seed, n_jobs=-1, **params)
    model.fit(train[cols], train["y"], eval_set=[(val[cols], val["y"])], verbose=False)
    return model


def fit_fixed(train, params, cols, n_estimators, seed=42):
    model = xgb.XGBRegressor(n_estimators=n_estimators, tree_method="hist", objective="reg:squarederror",
                             random_state=seed, n_jobs=-1, **params)
    model.fit(train[cols], train["y"], verbose=False)
    return model
