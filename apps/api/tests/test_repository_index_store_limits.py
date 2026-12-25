import pytest

from odei_api.services.repository_index_store import (
    _bounded_query_limit,
    _validated_symbol_query,
)


@pytest.mark.parametrize(
    ("value", "maximum", "expected"),
    [(1, 50, 1), (50, 50, 50), (5000, 5000, 5000)],
)
def test_bounded_query_limit_accepts_values_inside_budget(value, maximum, expected):
    assert _bounded_query_limit(value, maximum=maximum) == expected


@pytest.mark.parametrize("value", [0, -1, 51, True, False, 1.5, "10", None])
def test_bounded_query_limit_rejects_invalid_or_excessive_values(value):
    with pytest.raises(ValueError):
        _bounded_query_limit(value, maximum=50)


@pytest.mark.parametrize("name", ["main", "MySymbol_2", "a" * 256])
def test_validated_symbol_query_accepts_bounded_names(name):
    assert _validated_symbol_query(name) == name


@pytest.mark.parametrize("name", ["", "a" * 257, None, 42, True])
def test_validated_symbol_query_rejects_empty_non_string_and_oversized_names(name):
    with pytest.raises(ValueError):
        _validated_symbol_query(name)
