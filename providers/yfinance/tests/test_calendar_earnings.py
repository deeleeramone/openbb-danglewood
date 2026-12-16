"""Yahoo reports current earnings, not prior-period earnings."""

import math

import pytest

from openbb_yfinance.models.calendar_earnings import YFinanceCalendarEarningsFetcher


@pytest.mark.parametrize("reported", [0.29, 0, -1.25, None, float("nan")])
def test_reported_eps_belongs_to_this_event(reported):
    fetcher = YFinanceCalendarEarningsFetcher
    row = {
        "Symbol": "ABC",
        "Event Start Date": "2026-11-05",
        "Reported EPS": reported,
        "EPS Estimate": 0.30,
        "Surprise(%)": -2.81,
    }
    result = fetcher.transform_data(fetcher.transform_query({}), [row])[0]
    assert result.eps_previous is None
    assert result.eps_actual == (
        None if reported is not None and math.isnan(reported) else reported
    )
    assert result.eps_consensus == 0.30
    assert result.eps_surprise_percent == -2.81
