"""Pure, deterministic partner-return calculation primitives.

This module does not collect money, hold balances, create payable obligations,
or invoke payment providers. All amounts are integer minor units in one ISO
4217 currency per calculation. Callers must validate ISO 4217 membership and
supply amounts at that currency's minor-unit exponent; this module validates
only the uppercase three-letter token. Provider settlement and legal approval remain
separate prerequisites for any future payout integration.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

CALCULATION_VERSION = "partner-return-v1"
# Persisted monetary values use signed BSON/SQL-compatible 64-bit minor units.
MAX_MINOR_UNITS = (1 << 63) - 1
_CURRENCY = re.compile(r"^[A-Z]{3}$")


class PartnerFinanceValidationError(ValueError):
    """A partner-return calculation contains invalid or inconsistent inputs."""


@dataclass(frozen=True, slots=True)
class PartnerReturnInputs:
    currency: str
    settled_receipts_minor: int
    refunds_minor: int
    chargebacks_minor: int
    indirect_taxes_minor: int
    payment_fees_minor: int
    excluded_receipts_minor: int
    agreed_direct_costs_minor: int
    required_reserves_minor: int
    share_basis_points: int
    remaining_contract_cap_minor: int


@dataclass(frozen=True, slots=True)
class PartnerReturnSnapshot:
    calculation_version: str
    currency: str
    settled_receipts_minor: int
    deductions_minor: int
    eligible_net_receipts_minor: int
    agreed_direct_costs_minor: int
    required_reserves_minor: int
    distributable_base_minor: int
    share_basis_points: int
    uncapped_return_minor: int
    remaining_contract_cap_minor: int
    partner_return_minor: int


def _non_negative_integer(name: str, value: int) -> None:
    if (
        not isinstance(value, int)
        or isinstance(value, bool)
        or value < 0
        or value > MAX_MINOR_UNITS
    ):
        raise PartnerFinanceValidationError(
            f"{name} must be a non-negative signed 64-bit integer minor-unit amount"
        )


def calculate_partner_return(inputs: PartnerReturnInputs) -> PartnerReturnSnapshot:
    """Calculate a reproducible, capped partner return without floating point.

    Percentage arithmetic uses basis points and floors to the smallest currency
    minor unit. Inputs must be a frozen snapshot of settled, reconciled values;
    this function intentionally performs no I/O or external side effects.
    """
    if not isinstance(inputs, PartnerReturnInputs):
        raise PartnerFinanceValidationError("inputs must be PartnerReturnInputs")
    if not isinstance(inputs.currency, str) or not _CURRENCY.fullmatch(inputs.currency):
        raise PartnerFinanceValidationError("currency must be an uppercase three-letter currency token")

    amount_fields = (
        "settled_receipts_minor",
        "refunds_minor",
        "chargebacks_minor",
        "indirect_taxes_minor",
        "payment_fees_minor",
        "excluded_receipts_minor",
        "agreed_direct_costs_minor",
        "required_reserves_minor",
        "remaining_contract_cap_minor",
    )
    for field in amount_fields:
        _non_negative_integer(field, getattr(inputs, field))

    share = inputs.share_basis_points
    if not isinstance(share, int) or isinstance(share, bool) or not 0 <= share <= 10_000:
        raise PartnerFinanceValidationError("share_basis_points must be an integer from 0 to 10000")

    deductions = (
        inputs.refunds_minor
        + inputs.chargebacks_minor
        + inputs.indirect_taxes_minor
        + inputs.payment_fees_minor
        + inputs.excluded_receipts_minor
    )
    if deductions > MAX_MINOR_UNITS:
        raise PartnerFinanceValidationError(
            "combined deductions exceed the supported signed 64-bit minor-unit range"
        )
    eligible = max(0, inputs.settled_receipts_minor - deductions)
    distributable = max(
        0,
        eligible - inputs.agreed_direct_costs_minor - inputs.required_reserves_minor,
    )
    uncapped = distributable * share // 10_000
    payable_calculation = min(uncapped, inputs.remaining_contract_cap_minor)

    return PartnerReturnSnapshot(
        calculation_version=CALCULATION_VERSION,
        currency=inputs.currency,
        settled_receipts_minor=inputs.settled_receipts_minor,
        deductions_minor=deductions,
        eligible_net_receipts_minor=eligible,
        agreed_direct_costs_minor=inputs.agreed_direct_costs_minor,
        required_reserves_minor=inputs.required_reserves_minor,
        distributable_base_minor=distributable,
        share_basis_points=share,
        uncapped_return_minor=uncapped,
        remaining_contract_cap_minor=inputs.remaining_contract_cap_minor,
        partner_return_minor=payable_calculation,
    )
