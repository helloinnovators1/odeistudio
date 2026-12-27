"""Net-return performance metrics for ODEI Quant research and evaluation.

Inputs must be periodic returns after every trading cost. This module does
not create an out-of-sample split, prove data provenance, annualize results,
or establish statistical significance. Callers must supply genuinely held-out
chronological observations and disclose the sampling frequency separately.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import TypeAlias

Numeric: TypeAlias = Decimal | int | float | str


class PerformanceMetricsError(ValueError):
    """Raised when the supplied net-return observations are invalid."""


@dataclass(frozen=True, slots=True)
class NetPerformanceMetrics:
    observations: int
    starting_equity: Decimal
    ending_equity: Decimal
    total_return: Decimal
    mean_period_return: Decimal
    risk_free_rate_per_period: Decimal
    sample_volatility: Decimal
    sharpe_per_period: Decimal | None
    maximum_drawdown: Decimal
    trade_count: int
    win_rate: Decimal | None
    profit_factor: Decimal | None


def _decimal(value: object, field: str) -> Decimal:
    if isinstance(value, bool) or value is None:
        raise PerformanceMetricsError(f"{field} must be a finite decimal")
    try:
        result = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise PerformanceMetricsError(f"{field} must be a finite decimal") from exc
    if not result.is_finite():
        raise PerformanceMetricsError(f"{field} must be a finite decimal")
    if result != 0 and (result.adjusted() > 30 or result.adjusted() < -30):
        raise PerformanceMetricsError(f"{field} magnitude is outside supported bounds")
    return result


def evaluate_net_performance(
    *,
    period_net_returns: Sequence[Numeric],
    starting_equity: Numeric,
    trade_net_pnls: Sequence[Numeric] = (),
    risk_free_rate_per_period: Numeric = Decimal(0),
) -> NetPerformanceMetrics:
    """Calculate unannualized metrics from chronological, cost-complete returns.

    Period returns are fractional (0.01 means +1%) and must already be net of
    all fees, spread, slippage, funding, borrow and other costs. Returns at or
    below -100% are invalid. Sample volatility and Sharpe use sample standard
    deviation; the default per-period risk-free rate is zero. Sharpe is
    per-period and must not be compared across frequencies
    without an explicit annualization convention.
    """
    if (
        not isinstance(period_net_returns, Sequence)
        or isinstance(period_net_returns, (str, bytes))
        or len(period_net_returns) < 2
    ):
        raise PerformanceMetricsError("at least two chronological net-return observations are required")
    if (
        not isinstance(trade_net_pnls, Sequence)
        or isinstance(trade_net_pnls, (str, bytes))
    ):
        raise PerformanceMetricsError("trade_net_pnls must be a sequence")

    equity = _decimal(starting_equity, "starting_equity")
    risk_free = _decimal(risk_free_rate_per_period, "risk_free_rate_per_period")
    if risk_free <= Decimal(-1):
        raise PerformanceMetricsError("risk_free_rate_per_period must be greater than -100%")
    if equity <= 0:
        raise PerformanceMetricsError("starting_equity must be positive")

    returns = [_decimal(value, "period_net_return") for value in period_net_returns]
    if any(value <= Decimal(-1) for value in returns):
        raise PerformanceMetricsError("period net return cannot be at or below -100%")

    count = Decimal(len(returns))
    mean = sum(returns, Decimal(0)) / count
    squared_deviations = sum(((value - mean) ** 2 for value in returns), Decimal(0))
    variance = squared_deviations / Decimal(len(returns) - 1)
    volatility = variance.sqrt()
    excess_mean = mean - risk_free
    sharpe = excess_mean / volatility if volatility > 0 else None

    peak = equity
    current = equity
    max_drawdown = Decimal(0)
    for period_return in returns:
        current *= Decimal(1) + period_return
        if current > peak:
            peak = current
        drawdown = (peak - current) / peak
        if drawdown > max_drawdown:
            max_drawdown = drawdown

    trades = [_decimal(value, "trade_net_pnl") for value in trade_net_pnls]
    wins = sum((value for value in trades if value > 0), Decimal(0))
    losses = -sum((value for value in trades if value < 0), Decimal(0))
    trade_count = len(trades)
    win_rate = (
        Decimal(sum(1 for value in trades if value > 0)) / Decimal(trade_count)
        if trade_count else None
    )
    profit_factor = wins / losses if losses > 0 else None

    return NetPerformanceMetrics(
        observations=len(returns),
        starting_equity=equity,
        ending_equity=current,
        total_return=(current - equity) / equity,
        mean_period_return=mean,
        risk_free_rate_per_period=risk_free,
        sample_volatility=volatility,
        sharpe_per_period=sharpe,
        maximum_drawdown=max_drawdown,
        trade_count=trade_count,
        win_rate=win_rate,
        profit_factor=profit_factor,
    )
