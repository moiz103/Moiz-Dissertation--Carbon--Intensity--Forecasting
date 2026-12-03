import pandas as pd

VAL_START = pd.Timestamp("2024-10-16", tz="UTC")
TEST_START = pd.Timestamp("2025-10-16", tz="UTC")


def assign(tab, val_start=VAL_START, test_start=TEST_START):
    """Label rows by issue time and drop rows whose target spills into the next period."""
    split = pd.Series("train", index=tab.index)
    split[tab["issue_time"] >= val_start] = "val"
    split[tab["issue_time"] >= test_start] = "test"
    spill = ((split == "train") & (tab["target_time"] >= val_start)) | \
            ((split == "val") & (tab["target_time"] >= test_start))
    return tab.assign(split=split)[~spill]
