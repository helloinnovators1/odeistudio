"""Complete, explicit trading-cost accounting for ODEI Quant.

Gross P&L inputs must be calculated against a documented reference price
(e.g. decision-time midpoint) before execution costs. Do not pass execution
price P&L that already embeds spread, slippage or market impact: doing so
would double-count those components. Every cost is supplied in the same
account currency and deducted exactly once.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import TypeAlias

Numeric: TypeAlias = Decimal | int | float | str


class TradingAccountingError(ValueError):
    """Raised when trading P&L or cost inputs are invalid."""


@dataclass(frozen=True, slots=True)
class TradingCostBreakdown:
    commission: Numeric = Decimal(0)
    exchange_fees: Numeric = Decimal(0)
    regulatory_fees: Numeric = Decimal(0)
    spread_cost: Numeric = Decimal(0)
    slippage_cost: Numeric = Decimal(0)
    market_impact_cost: Numeric = Decimal(0)
    funding_cost: Numeric = Decimal(0)
    borrow_cost: Numeric = Decimal(0)
    other_costs: Numeric = Decimal(0)


@dataclass(frozen=True, slots=True)
class NetPerformance:
    gross_realized_pnl: Decimal
    gross_unrealized_pnl: Decimal
    total_costs: Decimal
    net_pnl: Decimal
    starting_equity: Decimal
    net_return_pct: Decimal
    costs: TradingCostBreakdown


_COST_FIELDS = (
    "commission",
    "exchange_fees",
    "regulatory_fees",
    "spread_cost",
    "slippage_cost",
    "market_impact_cost",
    "funding_cost",
    "borrow_cost",
    "other_costs",
)


def _decimal(value: object, field: str) -> Decimal:
    if isinstance(value, bool) or value is None:
        raise TradingAccountingError(f"{field} must be a finite decimal")
    try:
        result = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise TradingAccountingError(f"{field} must be a finite decimal") from exc
    if not result.is_finite():
        raise TradingAccountingError(f"{field} must be a finite decimal")
    if result != 0 and (result.adjusted() > 30 or result.adjusted() < -30):
        raise TradingAccountingError(f"{field} magnitude is outside supported bounds")
    return result


def calculate_net_performance(
    *,
    gross_realized_pnl: Numeric,
    gross_unrealized_pnl: Numeric,
    starting_equity: Numeric,
    costs: TradingCostBreakdown,
) -> NetPerformance:
    """Return cost-complete net P&L and return, failing closed on bad inputs.

    The caller must provide all accrued costs through the valuation timestamp,
    including fees, spread, slippage, market impact, funding and borrow. Missing
    costs cannot be inferred here. Gross realized/unrealized P&L must exclude
    every cost item represented in TradingCostBreakdown.
    """
    if not isinstance(costs, TradingCostBreakdown):
        raise TradingAccountingError("a complete TradingCostBreakdown is required")
    realized = _decimal(gross_realized_pnl, "gross_realized_pnl")
    unrealized = _decimal(gross_unrealized_pnl, "gross_unrealized_pnl")
    equity = _decimal(starting_equity, "starting_equity")
    if equity <= 0:
        raise TradingAccountingError("starting_equity must be positive")

    cost_values: dict[str, Decimal] = {}
    for field in _COST_FIELDS:
        amount = _decimal(getattr(costs, field), field)
        if amount < 0:
            raise TradingAccountingError(f"{field} cannot be negative")
        cost_values[field] = amount

    total_costs = sum(cost_values.values(), Decimal(0))
    net_pnl = realized + unrealized - total_costs
    net_return_pct = (net_pnl / equity) * Decimal(100)
    return NetPerformance(
        gross_realized_pnl=realized,
        gross_unrealized_pnl=unrealized,
        total_costs=total_costs,
        net_pnl=net_pnl,
        starting_equity=equity,
        net_return_pct=net_return_pct,
        costs=TradingCostBreakdown(**cost_values),
    )
