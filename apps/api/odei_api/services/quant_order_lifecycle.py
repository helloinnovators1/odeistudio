"""Pure event-driven order lifecycle reducer for ODEI Quant.

This module validates legal state transitions and idempotent event application.
It is deliberately not a broker adapter or durable order store. Persistence,
venue reconciliation and atomic event insertion must be supplied by the OMS.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from decimal import Decimal, InvalidOperation
from enum import Enum


class OrderState(str, Enum):
    CREATED = "created"
    RISK_APPROVED = "risk_approved"
    SUBMITTING = "submitting"
    UNKNOWN = "unknown"
    ACKNOWLEDGED = "acknowledged"
    PARTIALLY_FILLED = "partially_filled"
    CANCEL_PENDING = "cancel_pending"
    REPLACE_PENDING = "replace_pending"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
    EXPIRED = "expired"
    RECONCILIATION_REQUIRED = "reconciliation_required"


class OrderEventKind(str, Enum):
    RISK_APPROVED = "risk_approved"
    SUBMISSION_STARTED = "submission_started"
    SUBMISSION_UNKNOWN = "submission_unknown"
    VENUE_ACKNOWLEDGED = "venue_acknowledged"
    VENUE_REJECTED = "venue_rejected"
    FILL = "fill"
    CANCEL_REQUESTED = "cancel_requested"
    CANCELLED = "cancelled"
    REPLACE_REQUESTED = "replace_requested"
    REPLACE_ACKNOWLEDGED = "replace_acknowledged"
    EXPIRED = "expired"
    RECONCILIATION_REQUIRED = "reconciliation_required"
    RECONCILED_OPEN = "reconciled_open"
    RECONCILED_CANCELLED = "reconciled_cancelled"
    RECONCILED_REJECTED = "reconciled_rejected"
    RECONCILED_FILL = "reconciled_fill"


class OrderTransitionError(ValueError):
    """Raised when an order event is invalid or illegal for its current state."""


def _quantity(value: object, field: str) -> Decimal:
    if isinstance(value, bool) or value is None:
        raise OrderTransitionError(f"{field} must be a positive finite decimal")
    try:
        result = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise OrderTransitionError(f"{field} must be a positive finite decimal") from exc
    if not result.is_finite() or result <= 0 or result.adjusted() > 30:
        raise OrderTransitionError(f"{field} must be a positive finite decimal")
    return result


@dataclass(frozen=True, slots=True)
class OrderLifecycle:
    order_id: str
    client_order_id: str
    quantity: Decimal
    state: OrderState = OrderState.CREATED
    filled_quantity: Decimal = Decimal(0)
    version: int = 0
    processed_event_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.order_id, str) or not self.order_id.strip():
            raise OrderTransitionError("order_id is required")
        if not isinstance(self.client_order_id, str) or not self.client_order_id.strip():
            raise OrderTransitionError("client_order_id is required")
        total = _quantity(self.quantity, "quantity")
        if isinstance(self.filled_quantity, bool):
            raise OrderTransitionError("filled_quantity is invalid")
        try:
            filled = Decimal(str(self.filled_quantity))
        except (InvalidOperation, TypeError, ValueError) as exc:
            raise OrderTransitionError("filled_quantity is invalid") from exc
        if not filled.is_finite() or filled < 0 or filled > total:
            raise OrderTransitionError("filled_quantity is outside the order quantity")
        if not isinstance(self.state, OrderState):
            raise OrderTransitionError("order state is invalid")
        if self.state == OrderState.FILLED and filled != total:
            raise OrderTransitionError("filled orders must have the full order quantity")
        if self.state == OrderState.PARTIALLY_FILLED and not Decimal(0) < filled < total:
            raise OrderTransitionError("partially filled orders require a partial fill quantity")
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 0:
            raise OrderTransitionError("order version is invalid")
        if (
            not isinstance(self.processed_event_ids, tuple)
            or any(not isinstance(item, str) or not item for item in self.processed_event_ids)
            or len(set(self.processed_event_ids)) != len(self.processed_event_ids)
        ):
            raise OrderTransitionError("processed event IDs are invalid")
        object.__setattr__(self, "quantity", total)
        object.__setattr__(self, "filled_quantity", filled)


@dataclass(frozen=True, slots=True)
class OrderEvent:
    event_id: str
    kind: OrderEventKind | str
    quantity: Decimal | int | float | str | None = None


def _filled_state(filled: Decimal, total: Decimal) -> OrderState:
    return OrderState.FILLED if filled == total else OrderState.PARTIALLY_FILLED


def apply_order_event(order: OrderLifecycle, event: OrderEvent) -> OrderLifecycle:
    """Apply one venue/OMS event; duplicate event IDs are idempotent.

    An UNKNOWN submission can only be resolved by venue acknowledgement,
    rejection, fill or explicit reconciliation. It cannot be resubmitted by
    this state machine. Late fills during cancel/replace remain valid facts.
    """
    if not isinstance(order, OrderLifecycle) or not isinstance(event, OrderEvent):
        raise OrderTransitionError("order and event objects are required")
    if not isinstance(event.event_id, str) or not event.event_id.strip():
        raise OrderTransitionError("event_id is required")
    if event.event_id in order.processed_event_ids:
        return order
    kind = event.kind.value if isinstance(event.kind, OrderEventKind) else event.kind
    if not isinstance(kind, str):
        raise OrderTransitionError("event kind is invalid")

    state = order.state
    next_state = state
    next_filled = order.filled_quantity

    if kind == OrderEventKind.RISK_APPROVED.value and state == OrderState.CREATED:
        next_state = OrderState.RISK_APPROVED
    elif kind == OrderEventKind.SUBMISSION_STARTED.value and state == OrderState.RISK_APPROVED:
        next_state = OrderState.SUBMITTING
    elif kind == OrderEventKind.SUBMISSION_UNKNOWN.value and state == OrderState.SUBMITTING:
        next_state = OrderState.UNKNOWN
    elif kind == OrderEventKind.VENUE_ACKNOWLEDGED.value and state in {
        OrderState.SUBMITTING, OrderState.UNKNOWN, OrderState.REPLACE_PENDING,
        OrderState.RECONCILIATION_REQUIRED,
    }:
        next_state = _filled_state(next_filled, order.quantity) if next_filled else OrderState.ACKNOWLEDGED
    elif kind == OrderEventKind.VENUE_REJECTED.value and state in {
        OrderState.SUBMITTING, OrderState.UNKNOWN, OrderState.RECONCILIATION_REQUIRED,
    }:
        next_state = OrderState.REJECTED
    elif kind in {OrderEventKind.FILL.value, OrderEventKind.RECONCILED_FILL.value} and state in {
        OrderState.UNKNOWN, OrderState.ACKNOWLEDGED, OrderState.PARTIALLY_FILLED,
        OrderState.CANCEL_PENDING, OrderState.REPLACE_PENDING,
        OrderState.RECONCILIATION_REQUIRED, OrderState.CANCELLED,
        OrderState.EXPIRED, OrderState.REJECTED,
    }:
        amount = _quantity(event.quantity, "fill quantity")
        remaining = order.quantity - next_filled
        if amount > remaining:
            raise OrderTransitionError("fill quantity exceeds the remaining order quantity")
        next_filled += amount
        if state in {
            OrderState.CANCELLED, OrderState.EXPIRED, OrderState.REJECTED,
            OrderState.RECONCILIATION_REQUIRED,
        }:
            # A fill after a terminal event or during an unresolved discrepancy
            # is a fact to retain, not proof that reconciliation is complete.
            next_state = OrderState.RECONCILIATION_REQUIRED
        elif next_filled == order.quantity:
            next_state = OrderState.FILLED
        elif state in {OrderState.CANCEL_PENDING, OrderState.REPLACE_PENDING}:
            next_state = state
        else:
            next_state = OrderState.PARTIALLY_FILLED
    elif kind == OrderEventKind.CANCEL_REQUESTED.value and state in {
        OrderState.ACKNOWLEDGED, OrderState.PARTIALLY_FILLED,
    }:
        next_state = OrderState.CANCEL_PENDING
    elif kind == OrderEventKind.CANCELLED.value and state == OrderState.CANCEL_PENDING:
        next_state = OrderState.CANCELLED
    elif kind == OrderEventKind.REPLACE_REQUESTED.value and state in {
        OrderState.ACKNOWLEDGED, OrderState.PARTIALLY_FILLED,
    }:
        next_state = OrderState.REPLACE_PENDING
    elif kind == OrderEventKind.REPLACE_ACKNOWLEDGED.value and state == OrderState.REPLACE_PENDING:
        next_state = (
            _filled_state(next_filled, order.quantity)
            if next_filled else OrderState.ACKNOWLEDGED
        )
    elif kind == OrderEventKind.EXPIRED.value and state in {
        OrderState.ACKNOWLEDGED, OrderState.PARTIALLY_FILLED,
    }:
        next_state = OrderState.EXPIRED
    elif kind == OrderEventKind.RECONCILIATION_REQUIRED.value:
        next_state = OrderState.RECONCILIATION_REQUIRED
    elif kind == OrderEventKind.RECONCILED_OPEN.value and state in {
        OrderState.UNKNOWN, OrderState.RECONCILIATION_REQUIRED,
    }:
        next_state = (
            _filled_state(next_filled, order.quantity)
            if next_filled else OrderState.ACKNOWLEDGED
        )
    elif kind == OrderEventKind.RECONCILED_CANCELLED.value and state in {
        OrderState.UNKNOWN, OrderState.CANCEL_PENDING, OrderState.RECONCILIATION_REQUIRED,
    }:
        next_state = (
            OrderState.FILLED
            if next_filled == order.quantity else OrderState.CANCELLED
        )
    elif kind == OrderEventKind.RECONCILED_REJECTED.value and state in {
        OrderState.UNKNOWN, OrderState.SUBMITTING, OrderState.RECONCILIATION_REQUIRED,
    }:
        next_state = OrderState.REJECTED
    else:
        raise OrderTransitionError(
            f"event {kind!r} is not valid while order is {state.value!r}"
        )

    return replace(
        order,
        state=next_state,
        filled_quantity=next_filled,
        version=order.version + 1,
        processed_event_ids=(*order.processed_event_ids, event.event_id),
    )
