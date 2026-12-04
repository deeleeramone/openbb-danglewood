"""Offline integration tests for host-controlled SDK frame acquisition."""

from unittest.mock import Mock

import pandas as pd
import pytest
import yfinance

from openbb_yfinance import fetch_with_frame_reader, yfinance_provider


def model_key(model):
    fetchers = yfinance_provider.fetcher_dict
    return model if model in fetchers else f"Yf{model}"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("model", "symbol"),
    [
        ("EquityHistorical", "AAA"),
        ("EtfHistorical", "BBB"),
        ("IndexHistorical", "^GSPC"),
        ("CurrencyHistorical", "EURUSD"),
        ("CryptoHistorical", "BTCUSD"),
        ("FuturesHistorical", "GC=F"),
    ],
)
async def test_history_replay_skips_sdk(monkeypatch, model, symbol):
    download = Mock(side_effect=AssertionError("unexpected live download"))
    monkeypatch.setattr(yfinance, "download", download)
    frame = pd.DataFrame(
        [[10, 12, 9, 11, 11, 100]],
        columns=["Open", "High", "Low", "Close", "Adj Close", "Volume"],
        index=pd.DatetimeIndex(["2024-01-02"], name="Date"),
    )
    reader = Mock(return_value=frame)
    rows = await fetch_with_frame_reader(
        model_key(model),
        {"symbol": symbol, "start_date": "2024-01-01", "end_date": "2024-01-03"},
        reader=reader,
    )
    assert rows[0].close == 11
    reader.assert_called_once()
    download.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("model", "method", "metric"),
    [
        ("IncomeStatement", "get_income_stmt", "TotalRevenue"),
        ("BalanceSheet", "get_balance_sheet", "TotalAssets"),
        ("CashFlowStatement", "get_cash_flow", "OperatingCashFlow"),
    ],
)
async def test_statement_reader_controls_projected_value(
    monkeypatch, model, method, metric
):
    ticker = Mock()
    monkeypatch.setattr(yfinance, "Ticker", ticker)
    frame = pd.DataFrame([[11]], index=[metric], columns=pd.to_datetime(["2024-03-31"]))
    getattr(ticker.return_value, method).return_value = frame

    def reader(fetch):
        ticker.assert_not_called()
        pd.testing.assert_frame_equal(fetch(), frame)
        return frame.rename(columns={frame.columns[0]: pd.Timestamp("2023-12-31")})

    rows = await fetch_with_frame_reader(
        model_key(model), {"symbol": "AAA"}, reader=reader
    )
    assert rows[0].period_ending.isoformat() == "2023-12-31"
    ticker.assert_called_once_with("AAA")


@pytest.mark.asyncio
async def test_reader_failure_stops_before_download(monkeypatch):
    download = Mock(side_effect=AssertionError("unexpected live download"))
    monkeypatch.setattr(yfinance, "download", download)
    reader = Mock(side_effect=RuntimeError("acquisition unavailable"))
    with pytest.raises(RuntimeError, match="acquisition unavailable"):
        await fetch_with_frame_reader(
            model_key("EquityHistorical"), {"symbol": "AAA"}, reader=reader
        )
    download.assert_not_called()


@pytest.mark.asyncio
async def test_managed_entry_point_rejects_unsupported_model_before_sdk(monkeypatch):
    model = next(
        key for key in yfinance_provider.fetcher_dict if key.endswith("EquityQuote")
    )
    acquire = Mock(side_effect=AssertionError("unexpected SDK call"))
    monkeypatch.setattr(yfinance_provider.fetcher_dict[model], "fetch_data", acquire)
    with pytest.raises(ValueError, match="frame reader"):
        await fetch_with_frame_reader(model, {"symbol": "AAA"}, Mock())
    acquire.assert_not_called()


@pytest.mark.asyncio
async def test_reader_receives_original_download_before_projection(monkeypatch):
    columns = pd.MultiIndex.from_product(
        [["AAA"], ["Open", "High", "Low", "Close", "Adj Close", "Volume"]],
        names=["Ticker", "Price"],
    )
    frame = pd.DataFrame(
        [[10, 12, 9, 11, 10, 100]],
        columns=columns,
        index=pd.DatetimeIndex(["2024-01-02"], tz="America/New_York", name="Date"),
    )
    download = Mock(return_value=frame)
    monkeypatch.setattr(yfinance, "download", download)

    def reader(fetch):
        download.assert_not_called()
        raw = fetch()
        pd.testing.assert_frame_equal(raw, frame)
        replay = raw.copy()
        replay[("AAA", "Close")] = 99
        return replay

    rows = await fetch_with_frame_reader(
        model_key("EquityHistorical"),
        {"symbol": "AAA", "start_date": "2024-01-01", "end_date": "2024-01-03"},
        reader,
    )
    assert rows[0].close == 99
    assert download.call_args.kwargs["tickers"] == "AAA"
    assert download.call_args.kwargs["auto_adjust"] is False
