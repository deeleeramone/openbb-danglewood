from datetime import datetime, timezone
from unittest.mock import patch

import pytest

from openbb_yfinance.models.equity_profile import YFinanceEquityProfileFetcher


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("date", "expected"),
    [
        ("2025-09-30", "September"),
        ("2026-02-01", "January"),
        ("2026-02-02", "January"),
        ("2026-02-03", "January"),
        ("2026-02-04", "February"),
        ("2026-01-01", "December"),
    ],
)
async def test_fiscal_year_end_month(date, expected):
    timestamp = datetime.fromisoformat(date).replace(tzinfo=timezone.utc).timestamp()
    profile = await fetch_profile({"lastFiscalYearEnd": int(timestamp)})
    assert profile["fiscal_year_end_month"] == expected


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "info",
    [
        {},
        {"lastFiscalYearEnd": None},
        {"lastFiscalYearEnd": False},
        {"lastFiscalYearEnd": "unknown"},
        {"lastFiscalYearEnd": 10**30},
    ],
)
async def test_unavailable_fiscal_year_end_preserves_profile(info):
    profile = await fetch_profile(info)
    assert profile["symbol"] == "TEST"
    assert profile["fiscal_year_end_month"] is None


async def fetch_profile(info):
    with patch("yfinance.Ticker") as ticker:
        ticker.return_value.get_info.return_value = {"symbol": "TEST", **info}
        rows = await YFinanceEquityProfileFetcher.fetch_data({"symbol": "TEST"}, None)
    ticker.assert_called_once_with("TEST")
    return rows[0].model_dump()
