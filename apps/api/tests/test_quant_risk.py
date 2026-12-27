from odei_api.services.quant_risk import (
    MarketSnapshot,
    PortfolioSnapshot,
    PreTradeOrder,
    RiskLimits,
    evaluate_pretrade_risk,
)


def _inputs(**overrides):
    values = {
        "order": PreTradeOrder(side="buy", quantity="2", limit_price="100"),
        "portfolio": PortfolioSnapshot(
            equity="1000",
            buying_power="500",
            signed_position_notional="100",
            gross_exposure_notional="100",
            daily_realized_pnl="0",
        ),
        "market": MarketSnapshot(bid="99.9", ask="100.1", observed_at="999"),
        "limits": RiskLimits(
            max_order_notional="250",
            max_abs_position_notional="400",
            max_gross_leverage="2",
            max_daily_loss="100",
            max_spread_bps="30",
            max_market_age_seconds="5",
        ),
        "now": "1000",
    }
    values.update(overrides)
    return values


def test_pretrade_risk_approves_order_inside_all_limits():
    decision = evaluate_pretrade_risk(**_inputs())
    assert decision.approved is True
    assert decision.reasons == ()
    assert dict(decision.metrics)["order_notional"] == "200"


def test_pretrade_risk_fails_closed_when_kill_switch_is_active():
    decision = evaluate_pretrade_risk(**_inputs(), kill_switch_active=True)
    assert decision.approved is False
    assert "kill_switch_active" in decision.reasons


def test_pretrade_risk_rejects_stale_or_future_market_data():
    stale = evaluate_pretrade_risk(**_inputs(
        market=MarketSnapshot(bid="99.9", ask="100.1", observed_at="990"),
    ))
    future = evaluate_pretrade_risk(**_inputs(
        market=MarketSnapshot(bid="99.9", ask="100.1", observed_at="1001"),
    ))
    assert "market_data_stale_or_from_future" in stale.reasons
    assert "market_data_stale_or_from_future" in future.reasons


def test_pretrade_risk_rejects_wide_spread_and_invalid_quote():
    wide = evaluate_pretrade_risk(**_inputs(
        market=MarketSnapshot(bid="99", ask="101", observed_at="999"),
    ))
    invalid = evaluate_pretrade_risk(**_inputs(
        market=MarketSnapshot(bid="101", ask="100", observed_at="999"),
    ))
    assert "market_spread_exceeds_limit" in wide.reasons
    assert "invalid_market_quote" in invalid.reasons


def test_pretrade_risk_rejects_order_and_projected_position_limit_breaches():
    decision = evaluate_pretrade_risk(**_inputs(
        order=PreTradeOrder(side="buy", quantity="4", limit_price="100"),
    ))
    assert "order_notional_exceeds_limit" in decision.reasons
    assert "position_notional_exceeds_limit" in decision.reasons


def test_pretrade_risk_rejects_short_exposure_without_explicit_permission():
    decision = evaluate_pretrade_risk(**_inputs(
        order=PreTradeOrder(side="sell", quantity="2", limit_price="100"),
    ))
    assert "short_exposure_not_permitted" in decision.reasons


def test_pretrade_risk_rejects_leverage_and_insufficient_buying_power():
    leverage = evaluate_pretrade_risk(**_inputs(
        portfolio=PortfolioSnapshot(
            equity="100", buying_power="500",
            signed_position_notional="100", gross_exposure_notional="100",
            daily_realized_pnl="0",
        ),
    ))
    buying_power = evaluate_pretrade_risk(**_inputs(
        portfolio=PortfolioSnapshot(
            equity="1000", buying_power="100",
            signed_position_notional="100", gross_exposure_notional="100",
            daily_realized_pnl="0",
        ),
    ))
    assert "gross_leverage_exceeds_limit" in leverage.reasons
    assert "insufficient_buying_power" in buying_power.reasons


def test_pretrade_risk_rejects_daily_loss_limit():
    decision = evaluate_pretrade_risk(**_inputs(
        portfolio=PortfolioSnapshot(
            equity="1000", buying_power="500",
            signed_position_notional="100", gross_exposure_notional="100",
            daily_realized_pnl="-100",
        ),
    ))
    assert "daily_loss_limit_reached" in decision.reasons


def test_pretrade_risk_rejects_malformed_non_finite_and_boolean_inputs():
    malformed = evaluate_pretrade_risk(**_inputs(
        order=PreTradeOrder(side="buy", quantity=True, limit_price="100"),
    ))
    non_finite = evaluate_pretrade_risk(**_inputs(
        market=MarketSnapshot(bid="NaN", ask="100.1", observed_at="999"),
    ))
    bad_kill_switch = evaluate_pretrade_risk(**_inputs(), kill_switch_active="false")
    assert malformed.approved is False
    assert "invalid_or_non_finite_risk_input" in malformed.reasons
    assert "invalid_or_non_finite_risk_input" in non_finite.reasons
    assert bad_kill_switch.reasons == ("invalid_kill_switch_state",)


def test_pretrade_risk_rejects_unhashable_side_and_extreme_numeric_values():
    bad_side = evaluate_pretrade_risk(**_inputs(
        order=PreTradeOrder(side=["buy"], quantity="2", limit_price="100"),
    ))
    extreme = evaluate_pretrade_risk(**_inputs(
        order=PreTradeOrder(side="buy", quantity="1e999999", limit_price="100"),
    ))
    assert bad_side.approved is False
    assert "invalid_order_side" in bad_side.reasons
    assert "invalid_or_non_finite_risk_input" in extreme.reasons


def test_pretrade_risk_rejects_inconsistent_portfolio_snapshot():
    decision = evaluate_pretrade_risk(**_inputs(
        portfolio=PortfolioSnapshot(
            equity="1000", buying_power="500",
            signed_position_notional="200", gross_exposure_notional="100",
            daily_realized_pnl="0",
        ),
    ))
    assert "portfolio_exposure_snapshot_inconsistent" in decision.reasons
