from decimal import Decimal

import pytest

from odei_api.services.quant_accounting import (
    TradingAccountingError,
    TradingCostBreakdown,
    calculate_net_performance,
)


def _costs(**overrides):
    values = {
        "commission": "0", "exchange_fees": "0", "regulatory_fees": "0",
        "spread_cost": "0", "slippage_cost": "0", "market_impact_cost": "0",
        "funding_cost": "0", "borrow_cost": "0", "other_costs": "0",
    }
    values.update(overrides)
    return TradingCostBreakdown(**values)


def test_net_performance_deducts_every_cost_component_exactly_once():
    costs = TradingCostBreakdown(
        commission="1.0",
        exchange_fees="0.5",
        regulatory_fees="0.25",
        spread_cost="2",
        slippage_cost="1.5",
        market_impact_cost="0.75",
        funding_cost="0.4",
        borrow_cost="0.1",
        other_costs="0.5",
    )
    result = calculate_net_performance(
        gross_realized_pnl="120",
        gross_unrealized_pnl="-20",
        starting_equity="1000",
        costs=costs,
    )
    assert result.total_costs == Decimal("7.00")
    assert result.net_pnl == Decimal("93.00")
    assert result.net_return_pct == Decimal("9.300")
    assert result.costs.commission == Decimal("1.0")
    assert result.costs.funding_cost == Decimal("0.4")
    assert result.costs.slippage_cost == Decimal("1.5")


def test_net_performance_preserves_losses_and_negative_returns():
    result = calculate_net_performance(
        gross_realized_pnl="-12",
        gross_unrealized_pnl="-3",
        starting_equity="500",
        costs=_costs(funding_cost="1"),
    )
    assert result.net_pnl == Decimal("-16")
    assert result.net_return_pct == Decimal("-3.2")


@pytest.mark.parametrize("field", [
    "commission", "exchange_fees", "regulatory_fees", "spread_cost",
    "slippage_cost", "market_impact_cost", "funding_cost", "borrow_cost",
    "other_costs",
])
def test_negative_cost_is_rejected(field):
    with pytest.raises(TradingAccountingError, match="cannot be negative"):
        calculate_net_performance(
            gross_realized_pnl="1",
            gross_unrealized_pnl="0",
            starting_equity="100",
            costs=_costs(**{field: "-0.01"}),
        )


@pytest.mark.parametrize("value", [True, False, None, "NaN", "Infinity", "-Infinity"])
def test_non_finite_or_boolean_pnl_inputs_are_rejected(value):
    with pytest.raises(TradingAccountingError):
        calculate_net_performance(
            gross_realized_pnl=value,
            gross_unrealized_pnl="0",
            starting_equity="100",
            costs=_costs(),
        )


@pytest.mark.parametrize("equity", [True, False, 0, -1, "NaN", "Infinity"])
def test_invalid_starting_equity_is_rejected(equity):
    with pytest.raises(TradingAccountingError):
        calculate_net_performance(
            gross_realized_pnl="1",
            gross_unrealized_pnl="0",
            starting_equity=equity,
            costs=TradingCostBreakdown(),
        )


def test_costs_cannot_be_omitted_or_passed_as_untyped_mapping():
    with pytest.raises(TradingAccountingError, match="TradingCostBreakdown"):
        calculate_net_performance(
            gross_realized_pnl="1",
            gross_unrealized_pnl="0",
            starting_equity="100",
            costs={"commission": "0"},
        )


def test_cost_breakdown_requires_every_component_explicitly():
    with pytest.raises(TypeError):
        TradingCostBreakdown(commission="0")
