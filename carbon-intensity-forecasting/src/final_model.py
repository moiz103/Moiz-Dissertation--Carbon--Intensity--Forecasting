"""Refits XGBoost, the best test-year model, on every available forecast for use in the dashboard."""
import json

import pandas as pd

from src.backtest import XGB_TREES
from src.config import PROCESSED, REPORTS, ROOT
from src.models import xgb
from src.train import TRAIN_ISSUE_HOURS

OUT = ROOT / "models" / "xgb_final.json"
META = ROOT / "models" / "xgb_final_meta.json"


def run():
    pool = pd.concat([pd.read_parquet(PROCESSED / f"features_short_range_h{h:02d}.parquet") for h in TRAIN_ISSUE_HOURS],
                     ignore_index=True)
    params = json.loads((REPORTS / "phase3_xgb.json").read_text())["best_params"]
    cols = xgb.feature_cols(pool)
    model = xgb.fit_fixed(pool, params, cols, XGB_TREES)
    model.save_model(OUT)
    META.write_text(json.dumps({"features": cols, "params": params, "trees": XGB_TREES,
                                "trained_on_issues": [str(pool.issue_time.min()), str(pool.issue_time.max())],
                                "rows": len(pool)}, indent=2))
    print(f"final XGBoost: {len(pool):,} rows, {len(cols)} features -> {OUT.name}")


if __name__ == "__main__":
    run()
