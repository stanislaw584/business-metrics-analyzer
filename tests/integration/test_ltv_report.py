import pytest

from src.ltv import build_ltv_report, load_customers

pytestmark = pytest.mark.integration


def write_csv(tmp_path, text):
    path = tmp_path / "customers.csv"
    path.write_text(text, encoding="utf-8")
    return path


def test_report_from_csv(tmp_path):
    path = write_csv(
        tmp_path,
        "customer_id,orders_count,total_amount,lifetime_years\n"
        "1,4,6000,3\n"
        "2,2,3000,1\n"
        "3,6,9000,2\n",
    )

    report = build_ltv_report(load_customers(path))

    assert report == {
        "customers_count": 3,
        "average_order_value": 1500.0,
        "purchase_frequency": 4.0,
        "customer_lifetime": 2.0,
        "ltv": 12000.0,
    }


def test_missing_column(tmp_path):
    path = write_csv(tmp_path, "customer_id,orders_count\n1,4\n")

    with pytest.raises(ValueError, match="total_amount"):
        load_customers(path)


def test_empty_file(tmp_path):
    path = write_csv(tmp_path, "customer_id,orders_count,total_amount,lifetime_years\n")

    with pytest.raises(ValueError, match="нет клиентов"):
        build_ltv_report(load_customers(path))


def test_clients_without_orders(tmp_path):
    path = write_csv(
        tmp_path,
        "customer_id,orders_count,total_amount,lifetime_years\n1,0,0,1\n",
    )

    with pytest.raises(ValueError, match="нет заказов"):
        build_ltv_report(load_customers(path))
