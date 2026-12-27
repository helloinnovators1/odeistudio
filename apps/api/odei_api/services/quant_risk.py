"""Pure, fail-closed pre-trade risk evaluation for ODEI Quant.

This module deliberately has no broker, network, database, or model dependency.
It evaluates one proposed order against caller-supplied, already-reconciled
snapshots. It does not submit orders or replace account-level aggregation.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import TypeAlias

Numeric: TypeAlias = Decimal | int | float | str


@dataclass(frozen=True)
class PreTradeOrder:
    side: str
    quantity: Numeric
    limit_price: Numeric


@dataclass(frozen=True)
class PortfolioSnapshot:
    equity: Numeric
    buying_power: Numeric
    signed_position_notional: Numeric
    gross_exposure_notional: Numeric
    daily_net_pnl: Numeric


@dataclass(frozen=True)
class MarketSnapshot:
    bid: Numeric
    ask: Numeric
    observed_at: Numeric


@dataclass(frozen=True)
class RiskLimits:
    max_order_notional: Numeric
    max_abs_position_notional: Numeric
    max_gross_leverage: Numeric
    max_daily_loss: Numeric
    max_spread_bps: Numeric
    max_market_age_seconds: Numeric
    allow_short: bool = False


@dataclass(frozen=True)
class RiskDecision:
    approved: bool
    reasons: tuple[str, ...]
    metrics: tuple[tuple[str, str], ...]


def _decimal(value: object) -> Decimal:
    """Convert a finite numeric value without accepting booleans."""
    if isinstance(value, bool) or value is None:
        raise ValueError("not a numeric value")
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError("not a numeric value") from exc
    if not result.is_finite():
        raise ValueError("numeric value must be finite")
    if result != 0 and (result.adjusted() > 30 or result.adjusted() < -30):
        raise ValueError("numeric magnitude is outside the supported range")
    return result


def evaluate_pretrade_risk(
    order: PreTradeOrder,
    portfolio: PortfolioSnapshot,
    market: MarketSnapshot,
    limits: RiskLimits,
    *,
    now: Numeric,
    kill_switch_active: bool = False,
) -> RiskDecision:
    """Evaluate an order deterministically; any malformed input denies it.

    The caller must provide a fresh market snapshot and portfolio snapshot
    obtained from its trusted data/reconciliation layer. daily_net_pnl must
    include realized and unrealized P&L and accrued trading costs. Monetary
    values are denominated in one consistent account currency. Exposure is not inferred
    from unrelated instruments; gross exposure already includes the account's
    other positions and this instrument's current absolute position.
    """
    reasons: list[str] = []
    metrics: dict[str, str] = {}

    if not isinstance(kill_switch_active, bool):
        return RiskDecision(False, ("invalid_kill_switch_state",), ())
    if kill_switch_active:
        reasons.append("kill_switch_active")

    try:
        current_time = _decimal(now)
        quantity = _decimal(order.quantity)
        limit_price = _decimal(order.limit_price)
        equity = _decimal(portfolio.equity)
        buying_power = _decimal(portfolio.buying_power)
        current_position = _decimal(portfolio.signed_position_notional)
        gross_exposure = _decimal(portfolio.gross_exposure_notional)
        daily_pnl = _decimal(portfolio.daily_net_pnl)
        bid = _decimal(market.bid)
        ask = _decimal(market.ask)
        observed_at = _decimal(market.observed_at)
        max_order = _decimal(limits.max_order_notional)
        max_position = _decimal(limits.max_abs_position_notional)
        max_leverage = _decimal(limits.max_gross_leverage)
        max_daily_loss = _decimal(limits.max_daily_loss)
        max_spread = _decimal(limits.max_spread_bps)
        max_market_age = _decimal(limits.max_market_age_seconds)
    except (AttributeError, ValueError):
        return RiskDecision(False, tuple(dict.fromkeys((*reasons, "invalid_or_non_finite_risk_input"))), ())

    if not isinstance(order.side, str) or order.side not in {"buy", "sell"}:
        reasons.append("invalid_order_side")
    if quantity <= 0 or limit_price <= 0:
        reasons.append("order_quantity_and_price_must_be_positive")
    if equity <= 0 or buying_power < 0 or gross_exposure < 0:
        reasons.append("invalid_portfolio_capacity")
    if gross_exposure < abs(current_position):
        reasons.append("portfolio_exposure_snapshot_inconsistent")
    if min(max_order, max_position, max_leverage, max_daily_loss, max_market_age) <= 0:
        reasons.append("invalid_risk_limit")
    if max_spread < 0:
        reasons.append("invalid_spread_limit")
    if not isinstance(limits.allow_short, bool):
        reasons.append("invalid_short_permission")

    if bid <= 0 or ask <= 0 or ask < bid:
        reasons.append("invalid_market_quote")
        spread_bps = None
    else:
        midpoint = (bid + ask) / Decimal(2)
        spread_bps = ((ask - bid) / midpoint) * Decimal(10000)
        if spread_bps > max_spread:
            reasons.append("market_spread_exceeds_limit")

    market_age = current_time - observed_at
    if observed_at > current_time or market_age < 0 or market_age > max_market_age:
        reasons.append("market_data_stale_or_from_future")

    notional = quantity * limit_price
    signed_delta = notional if order.side == "buy" else -notional
    projected_position = current_position + signed_delta
    projected_gross = gross_exposure + abs(projected_position) - abs(current_position)

    metrics.update({
        "order_notional": str(notional),
        "projected_position_notional": str(projected_position),
        "projected_gross_exposure_notional": str(projected_gross),
        "market_age_seconds": str(market_age),
    })
    if spread_bps is not None:
        metrics["spread_bps"] = str(spread_bps)

    if notional > max_order:
        reasons.append("order_notional_exceeds_limit")
    if abs(projected_position) > max_position:
        reasons.append("position_notional_exceeds_limit")
    if projected_position < 0 and limits.allow_short is not True:
        reasons.append("short_exposure_not_permitted")
    if projected_gross < 0:
        reasons.append("projected_gross_exposure_invalid")
    elif equity > 0 and projected_gross / equity > max_leverage:
        reasons.append("gross_leverage_exceeds_limit")
    if order.side == "buy" and notional > buying_power:
        reasons.append("insufficient_buying_power")
    if daily_pnl <= -max_daily_loss:
        reasons.append("daily_loss_limit_reached")

    unique_reasons = tuple(dict.fromkeys(reasons))
    return RiskDecision(
        approved=not unique_reasons,
        reasons=unique_reasons,
        metrics=tuple(sorted(metrics.items())),
    )
