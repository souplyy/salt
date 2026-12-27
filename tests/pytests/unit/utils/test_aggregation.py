import pytest

from salt.utils.aggregation import aggregate, levelise


def test_negative_level_is_rejected():
    with pytest.raises(ValueError, match="non-negative integer"):
        aggregate({"foo": {"bar": "first"}}, {"foo": {"bar": "second"}}, level=-1)


@pytest.mark.parametrize("level", [-1, -10])
def test_negative_levelise_is_rejected(level):
    with pytest.raises(ValueError, match="non-negative integer"):
        levelise(level)
