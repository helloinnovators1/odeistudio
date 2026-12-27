import pytest

from odei_api.services.quant_order_lifecycle import (
    OrderEvent,
    OrderEventKind,
    OrderLifecycle,
    OrderState,
    OrderTransitionError,
    apply_order_event,
)


def _order():
    return OrderLifecycle(
        order_id="order-1",
        client_order_id="client-order-1",
        quantity="10",
    )


def _apply(order, kind, event_id, quantity=None):
    return apply_order_event(order, OrderEvent(
        event_id=event_id,
        kind=kind,
        quantity=quantity,
    ))


def test_order_lifecycle_requires_risk_approval_before_submission():
    order = _order()
    with pytest.raises(OrderTransitionError, match="not valid"):
        _apply(order, OrderEventKind.SUBMISSION_STARTED, "submit-1")
    approved = _apply(order, OrderEventKind.RISK_APPROVED, "risk-1")
    submitting = _apply(approved, OrderEventKind.SUBMISSION_STARTED, "submit-1")
    assert submitting.state == OrderState.SUBMITTING
    assert submitting.version == 2


def test_unknown_submission_cannot_be_blindly_retried():
    order = _apply(_order(), "risk_approved", "risk-1")
    order = _apply(order, "submission_started", "submit-1")
    order = _apply(order, "submission_unknown", "timeout-1")
    assert order.state == OrderState.UNKNOWN
    with pytest.raises(OrderTransitionError, match="not valid"):
        _apply(order, "submission_started", "submit-retry")
    reconciled = _apply(order, "reconciled_open", "venue-query-1")
    assert reconciled.state == OrderState.ACKNOWLEDGED


def test_fill_events_are_idempotent_and_cannot_overfill():
    order = _apply(_order(), "risk_approved", "risk-1")
    order = _apply(order, "submission_started", "submit-1")
    order = _apply(order, "venue_acknowledged", "ack-1")
    partial = _apply(order, "fill", "fill-1", "4")
    assert partial.state == OrderState.PARTIALLY_FILLED
    assert partial.filled_quantity == 4
    assert _apply(partial, "fill", "fill-1", "4") is partial
    with pytest.raises(OrderTransitionError, match="exceeds"):
        _apply(partial, "fill", "fill-2", "7")
    filled = _apply(partial, "fill", "fill-2", "6")
    assert filled.state == OrderState.FILLED
    assert filled.filled_quantity == 10


def test_partial_fill_during_cancel_preserves_cancel_pending_state():
    order = _apply(_order(), "risk_approved", "risk-1")
    order = _apply(order, "submission_started", "submit-1")
    order = _apply(order, "venue_acknowledged", "ack-1")
    order = _apply(order, "fill", "fill-1", "3")
    cancelling = _apply(order, "cancel_requested", "cancel-1")
    late_partial = _apply(cancelling, "fill", "fill-2", "2")
    assert late_partial.state == OrderState.CANCEL_PENDING
    assert late_partial.filled_quantity == 5
    cancelled = _apply(late_partial, "cancelled", "cancel-ack-1")
    assert cancelled.state == OrderState.CANCELLED
    assert cancelled.filled_quantity == 5


def test_fill_after_cancel_ack_requires_reconciliation():
    order = _apply(_order(), "risk_approved", "risk-1")
    order = _apply(order, "submission_started", "submit-1")
    order = _apply(order, "venue_acknowledged", "ack-1")
    order = _apply(order, "cancel_requested", "cancel-1")
    order = _apply(order, "cancelled", "cancel-ack-1")
    late_fill = _apply(order, "fill", "late-fill-1", "1")
    assert late_fill.state == OrderState.RECONCILIATION_REQUIRED
    assert late_fill.filled_quantity == 1


def test_replacement_preserves_inflight_state_until_venue_ack():
    order = _apply(_order(), "risk_approved", "risk-1")
    order = _apply(order, "submission_started", "submit-1")
    order = _apply(order, "venue_acknowledged", "ack-1")
    replacing = _apply(order, "replace_requested", "replace-1")
    partial = _apply(replacing, "fill", "fill-1", "2")
    assert partial.state == OrderState.REPLACE_PENDING
    acknowledged = _apply(partial, "replace_acknowledged", "replace-ack-1")
    assert acknowledged.state == OrderState.PARTIALLY_FILLED
    assert acknowledged.filled_quantity == 2


def test_fill_during_unresolved_reconciliation_does_not_clear_the_gate():
    order = _apply(_order(), "risk_approved", "risk-1")
    order = _apply(order, "submission_started", "submit-1")
    order = _apply(order, "submission_unknown", "timeout-1")
    order = _apply(order, "reconciliation_required", "mismatch-1")
    fill = _apply(order, "fill", "late-fill-1", "2")
    assert fill.state == OrderState.RECONCILIATION_REQUIRED
    assert fill.filled_quantity == 2
    reconciled = _apply(fill, "reconciled_open", "venue-open-1")
    assert reconciled.state == OrderState.PARTIALLY_FILLED


def test_order_lifecycle_rejects_inconsistent_terminal_fill_state():
    with pytest.raises(OrderTransitionError, match="full order quantity"):
        OrderLifecycle(
            order_id="order-1",
            client_order_id="client-order-1",
            quantity="10",
            state=OrderState.FILLED,
            filled_quantity="0",
        )


def test_ordinary_acknowledgement_cannot_clear_reconciliation_gate():
    order = _apply(_order(), "risk_approved", "risk-1")
    order = _apply(order, "submission_started", "submit-1")
    order = _apply(order, "submission_unknown", "timeout-1")
    order = _apply(order, "reconciliation_required", "mismatch-1")
    with pytest.raises(OrderTransitionError, match="not valid"):
        _apply(order, "venue_acknowledged", "late-ack-1")
    with pytest.raises(OrderTransitionError, match="not valid"):
        _apply(order, "venue_rejected", "late-reject-1")


def test_reconciliation_required_can_be_resolved_as_cancelled():
    order = _apply(_order(), "risk_approved", "risk-1")
    order = _apply(order, "submission_started", "submit-1")
    order = _apply(order, "submission_unknown", "timeout-1")
    order = _apply(order, "reconciliation_required", "mismatch-1")
    cancelled = _apply(order, "reconciled_cancelled", "venue-cancelled-1")
    assert cancelled.state == OrderState.CANCELLED


@pytest.mark.parametrize("quantity", [True, False, 0, -1, "NaN", "Infinity"])
def test_order_lifecycle_rejects_invalid_quantities(quantity):
    with pytest.raises(OrderTransitionError):
        OrderLifecycle(
            order_id="order-1",
            client_order_id="client-order-1",
            quantity=quantity,
        )
