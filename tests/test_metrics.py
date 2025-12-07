import numpy as np
import pandas as pd

from pipeline.metrics import calc_pct_change, calc_log_return, calc_rolling_volatility


def test_pct_change_and_log_return():
    df = pd.DataFrame({"close": [2.0, 3.0], "prev_close": [1.0, 3.0]})
    pct = calc_pct_change(df)
    log_ret = calc_log_return(df)

    assert pct.tolist() == [1.0, 0.0]
    np.testing.assert_almost_equal(log_ret.iloc[0], np.log(2.0))
    np.testing.assert_almost_equal(log_ret.iloc[1], 0.0)


def test_rolling_volatility_window_and_nans():
    log_ret = pd.Series(np.log(np.linspace(1.0, 1.1, 30)))
    vol = calc_rolling_volatility(log_ret, window=5, ann_factor=252)

    assert len(vol) == len(log_ret)
    assert vol.iloc[:4].isna().all()
