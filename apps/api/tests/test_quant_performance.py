from decimal import Decimal

import pytest

from odei_api.services.quant_performance import (
    PerformanceMetricsError,
    evaluate_net_performance,
)


def test_net_metrics_compound_returns_and_calculate_drawdown():
    result = evaluate_net_performance(
        period_net_returns=["0.10", "-0.20", "0.10"],
        starting_equity="1000",
        trade_net_pnls=["10", "-5", "15", "-10"],
    )
    assert result.observations == 3
    assert result.ending_equity == Decimal("968.00000")
    assert result.total_return == Decimal("-0.032")
    assert result.maximum_drawdown == Decimal("0.20")
    assert result.trade_count == 4
    assert result.win_rate == Decimal("0.5")
    assert result.profit_factor == Decimal("25") / Decimal("15")
    assert result.sharpe_per_period is not None


def test_sharpe_uses_explicit_per_period_risk_free_rate():
    result = evaluate_net_performance(
        period_net_returns=["0.02", "0.04", "0.03"],
        starting_equity="100",
        risk_free_rate_per_period="0.01",
    )
    expected_excess_mean = Decimal("0.02") - Decimal("0.01")
    assert result.risk_free_rate_per_period == Decimal("0.01")
    assert result.sharpe_per_period == expected_excess_mean / result.sample_volatility


def test_invalid_risk_free_rate_is_rejected():
    with pytest.raises(PerformanceMetricsError):
        evaluate_net_performance(
            period_net_returns=["0.01", "0.02"],
            starting_equity="100",
            risk_free_rate_per_period="NaN",
        )


def test_constant_returns_have_undefined_sharpe_not_infinity():
    result = evaluate_net_performance(
        period_net_returns=["0.01", "0.01", "0.01"],
        starting_equity="100",
    )
    assert result.sample_volatility == 0
    assert result.sharpe_per_period is None
    assert result.maximum_drawdown == 0
    assert result.trade_count == 0
    assert result.win_rate is None
    assert result.profit_factor is None


def test_losses_and_costs_are_reflected_when_returns_are_net():
    result = evaluate_net_performance(
        period_net_returns=["-0.02", "-0.01", "0.005"],
        starting_equity="1000",
        trade_net_pnls=["-20", "-10", "5"],
    )
    assert result.total_return < 0
    assert result.maximum_drawdown > 0
    assert result.win_rate == Decimal(1) / Decimal(3)
    assert result.profit_factor == Decimal(5) / Decimal(30)


@pytest.mark.parametrize("returns", [
    [], ["0.01"], "0.01,0.02", [True, "0.01"],
    ["NaN", "0.01"], ["Infinity", "0.01"],
    ["-1", "0.01"], ["-1.01", "0.01"],
])
def test_invalid_or_insufficient_net_returns_are_rejected(returns):
    with pytest.raises(PerformanceMetricsError):
        evaluate_net_performance(
            period_net_returns=returns,
            starting_equity="100",
        )


@pytest.mark.parametrize("equity", [True, False, 0, -1, "NaN", "Infinity"])
def test_invalid_starting_equity_is_rejected(equity):
    with pytest.raises(PerformanceMetricsError):
        evaluate_net_performance(
            period_net_returns=["0.01", "0.02"],
            starting_equity=equity,
        )


def test_invalid_trade_pnl_is_rejected():
    with pytest.raises(PerformanceMetricsError):
        evaluate_net_performance(
            period_net_returns=["0.01", "0.02"],
            starting_equity="100",
            trade_net_pnls=["5", "NaN"],
        )
