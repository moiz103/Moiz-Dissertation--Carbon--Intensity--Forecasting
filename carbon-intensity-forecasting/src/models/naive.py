def seasonal_naive(tab):
    """Same half-hour one week earlier."""
    return tab["y_lag_7d"].to_numpy()


def daily_naive(tab):
    """Same half-hour two days earlier, the most recent same-time value always known at issue."""
    return tab["y_lag_48h"].to_numpy()
