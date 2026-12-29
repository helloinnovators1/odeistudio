import pytest

from odei_api.services.partner_finance import (
    CALCULATION_VERSION,
    PartnerFinanceValidationError,
    PartnerReturnInputs,
    calculate_partner_return,
)


def _inputs(**overrides):
    values = {
        "currency": "UGX",
        "settled_receipts_minor": 100_000,
        "refunds_minor": 5_000,
        "chargebacks_minor": 2_000,
        "indirect_taxes_minor": 8_000,
        "payment_fees_minor": 3_000,
        "excluded_receipts_minor": 2_000,
        "agreed_direct_costs_minor": 10_000,
        "required_reserves_minor": 5_000,
        "share_basis_points": 2_500,
        "remaining_contract_cap_minor": 20_000,
    }
    values.update(overrides)
    return PartnerReturnInputs(**values)


def test_partner_return_uses_integer_minor_units_and_auditable_snapshot():
    result = calculate_partner_return(_inputs())
    assert result.calculation_version == CALCULATION_VERSION
    assert result.currency == "UGX"
    assert result.deductions_minor == 20_000
    assert result.eligible_net_receipts_minor == 80_000
    assert result.distributable_base_minor == 65_000
    assert result.uncapped_return_minor == 16_250
    assert result.partner_return_minor == 16_250


def test_partner_return_is_capped_by_remaining_contract_entitlement():
    result = calculate_partner_return(_inputs(remaining_contract_cap_minor=12_000))
    assert result.uncapped_return_minor == 16_250
    assert result.partner_return_minor == 12_000


def test_partner_return_floors_fractional_minor_units_without_float_rounding():
    result = calculate_partner_return(_inputs(
        settled_receipts_minor=3,
        refunds_minor=0,
        chargebacks_minor=0,
        indirect_taxes_minor=0,
        payment_fees_minor=0,
        excluded_receipts_minor=0,
        agreed_direct_costs_minor=0,
        required_reserves_minor=0,
        share_basis_points=3_333,
        remaining_contract_cap_minor=10,
    ))
    assert result.partner_return_minor == 0


def test_partner_return_never_goes_below_zero_when_deductions_exceed_receipts():
    result = calculate_partner_return(_inputs(
        settled_receipts_minor=100,
        refunds_minor=100,
        chargebacks_minor=10,
    ))
    assert result.eligible_net_receipts_minor == 0
    assert result.distributable_base_minor == 0
    assert result.partner_return_minor == 0


def test_partner_return_never_goes_below_zero_when_costs_exceed_net_receipts():
    result = calculate_partner_return(_inputs(agreed_direct_costs_minor=90_000))
    assert result.distributable_base_minor == 0
    assert result.partner_return_minor == 0


@pytest.mark.parametrize("field,value", [
    ("settled_receipts_minor", -1),
    ("refunds_minor", -1),
    ("chargebacks_minor", -1),
    ("indirect_taxes_minor", -1),
    ("payment_fees_minor", -1),
    ("excluded_receipts_minor", -1),
    ("agreed_direct_costs_minor", -1),
    ("required_reserves_minor", -1),
    ("remaining_contract_cap_minor", -1),
    ("settled_receipts_minor", True),
    ("settled_receipts_minor", 1.5),
    ("settled_receipts_minor", 1 << 63),
])
def test_partner_return_rejects_invalid_amounts(field, value):
    with pytest.raises(PartnerFinanceValidationError):
        calculate_partner_return(_inputs(**{field: value}))


@pytest.mark.parametrize("currency", ["ugx", "US", "US1", "USD ", "", None])
def test_partner_return_rejects_non_iso_currency_tokens(currency):
    with pytest.raises(PartnerFinanceValidationError):
        calculate_partner_return(_inputs(currency=currency))


@pytest.mark.parametrize("share", [-1, 10_001, True, 1.25])
def test_partner_return_rejects_invalid_share_basis_points(share):
    with pytest.raises(PartnerFinanceValidationError):
        calculate_partner_return(_inputs(share_basis_points=share))


def test_partner_return_rejects_non_snapshot_input():
    with pytest.raises(PartnerFinanceValidationError):
        calculate_partner_return({"currency": "UGX"})


def test_partner_return_zero_share_and_zero_cap_produce_zero_entitlement():
    zero_share = calculate_partner_return(_inputs(share_basis_points=0))
    zero_cap = calculate_partner_return(_inputs(remaining_contract_cap_minor=0))
    assert zero_share.partner_return_minor == 0
    assert zero_cap.partner_return_minor == 0


def test_partner_return_snapshot_is_immutable_and_reproducible():
    inputs = _inputs()
    first = calculate_partner_return(inputs)
    second = calculate_partner_return(inputs)
    assert first == second
    with pytest.raises((AttributeError, TypeError)):
        first.partner_return_minor = 0



def test_partner_return_rejects_combined_deductions_outside_signed_64_bit_range():
    maximum = (1 << 63) - 1
    with pytest.raises(PartnerFinanceValidationError, match="combined deductions"):
        calculate_partner_return(_inputs(
            settled_receipts_minor=maximum,
            refunds_minor=maximum,
            chargebacks_minor=1,
            indirect_taxes_minor=0,
            payment_fees_minor=0,
            excluded_receipts_minor=0,
        ))


def test_partner_return_accepts_maximum_signed_64_bit_minor_unit_value():
    maximum = (1 << 63) - 1
    result = calculate_partner_return(_inputs(
        settled_receipts_minor=maximum,
        refunds_minor=0,
        chargebacks_minor=0,
        indirect_taxes_minor=0,
        payment_fees_minor=0,
        excluded_receipts_minor=0,
        agreed_direct_costs_minor=0,
        required_reserves_minor=0,
        share_basis_points=10_000,
        remaining_contract_cap_minor=maximum,
    ))
    assert result.distributable_base_minor == maximum
    assert result.partner_return_minor == maximum
