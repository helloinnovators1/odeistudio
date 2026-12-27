import math

import pytest

from odei_api.services.repository_index_store import (
    _bounded_query_limit,
    _cosine_similarity,
    _validated_embedding_vector,
)


@pytest.mark.parametrize("limit", [True, False, 0, -1, 51, 1.5, "10", None])
def test_semantic_search_limit_rejects_boolean_and_invalid_values(limit):
    with pytest.raises(ValueError):
        _bounded_query_limit(limit, maximum=50)


@pytest.mark.parametrize("vector", [
    [0.1, -0.2, 0.3],
    [1, 2, 3],
])
def test_embedding_vector_accepts_finite_nonzero_numeric_values(vector):
    assert _validated_embedding_vector(vector, field="embedding") == vector


@pytest.mark.parametrize("vector", [
    [],
    [0, 0.0],
    [float("nan")],
    [float("inf")],
    [float("-inf")],
    [True, 0.5],
    [False],
    ["0.1"],
    [None],
    (0.1, 0.2),
    [0.1] * 8193,
    [10**10_000],
])
def test_embedding_vector_rejects_empty_zero_boolean_nonfinite_or_unbounded_values(vector):
    with pytest.raises(ValueError):
        _validated_embedding_vector(vector, field="embedding")


@pytest.mark.parametrize("vector", [
    [True, 0.5],
    [False],
    ["0.1"],
    [None],
    (0.1, 0.2),
])
def test_embedding_vector_rejects_boolean_and_non_numeric_types(vector):
    with pytest.raises(TypeError):
        _validated_embedding_vector(vector, field="embedding")


def test_embedding_vector_rejects_boolean_even_when_numeric():
    assert math.isfinite(1.0)
    with pytest.raises(TypeError):
        _validated_embedding_vector([1.0, True], field="embedding")


@pytest.mark.parametrize(
    ("left", "right", "expected"),
    [
        ([1e308, 1e308], [1e308, 1e308], 1.0),
        ([1e308, 0.0], [0.0, 1e308], 0.0),
        ([1e308, 0.0], [-1e308, 0.0], -1.0),
        ([1e-300, 1e-300], [1e-300, 1e-300], 1.0),
    ],
)
def test_cosine_similarity_is_stable_for_extreme_finite_values(left, right, expected):
    assert _cosine_similarity(left, right) == pytest.approx(expected)


def test_cosine_similarity_rejects_dimension_mismatch():
    with pytest.raises(ValueError, match="dimensions"):
        _cosine_similarity([1.0, 0.0], [1.0])


def test_embedding_vector_normalizes_integer_values_to_float():
    assert _validated_embedding_vector([1, -2, 3], field="embedding") == [1.0, -2.0, 3.0]
