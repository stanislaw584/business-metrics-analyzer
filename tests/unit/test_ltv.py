import pytest

from src.ltv import calculate_ltv


def test_ltv_basic():
    assert calculate_ltv(1500, 4, 3) == pytest.approx(18000)


def test_ltv_fractional_values():
    assert calculate_ltv(999.99, 2.5, 1.5) == pytest.approx(3749.9625)


@pytest.mark.parametrize("values", [(0, 4, 3), (1500, 0, 3), (1500, 4, 0)])
def test_ltv_zero_value(values):
    # нулевой чек, частота или срок жизни клиента дают нулевой LTV
    assert calculate_ltv(*values) == 0


@pytest.mark.parametrize("values", [(-1, 4, 3), (1500, -4, 3), (1500, 4, -3)])
def test_ltv_negative_value(values):
    with pytest.raises(ValueError):
        calculate_ltv(*values)
