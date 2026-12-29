import math

import pytest

from odei_api.services.parallel_jobs import _checkpoint


@pytest.mark.parametrize("value", [math.nan, math.inf, -math.inf])
@pytest.mark.parametrize(
    "checkpoint",
    [
        lambda value: {"score": value},
        lambda value: {"nested": {"score": value}},
        lambda value: {"items": [0, value]},
    ],
)
def test_checkpoint_rejects_non_finite_numbers(value, checkpoint):
    with pytest.raises(ValueError, match="non-finite number"):
        _checkpoint(checkpoint(value))


@pytest.mark.parametrize("value", [0.0, -0.0, 1.25, -42.5])
def test_checkpoint_accepts_finite_floats(value):
    normalized, digest = _checkpoint({"score": value})

    assert normalized == {"score": value}
    assert len(digest) == 64
