import pandas as pd

COLUMNS = ["customer_id", "orders_count", "total_amount", "lifetime_years"]


def calculate_ltv(average_order_value, purchase_frequency, customer_lifetime):
    """LTV = средний чек * частота покупок * срок жизни клиента."""
    values = (average_order_value, purchase_frequency, customer_lifetime)
    if any(value < 0 for value in values):
        raise ValueError("Значения не могут быть отрицательными")
    return average_order_value * purchase_frequency * customer_lifetime


def load_customers(path):
    """Читает CSV с клиентами: одна строка на клиента, заказы за год."""
    customers = pd.read_csv(path)
    missing = [column for column in COLUMNS if column not in customers.columns]
    if missing:
        raise ValueError("В файле нет колонок: " + ", ".join(missing))
    return customers


def build_ltv_report(customers):
    if customers.empty:
        raise ValueError("В файле нет клиентов")
    orders = customers["orders_count"].sum()
    if orders == 0:
        raise ValueError("У клиентов нет заказов")

    average_order_value = float(customers["total_amount"].sum() / orders)
    purchase_frequency = float(orders / len(customers))
    customer_lifetime = float(customers["lifetime_years"].mean())
    ltv = calculate_ltv(average_order_value, purchase_frequency, customer_lifetime)

    return {
        "customers_count": len(customers),
        "average_order_value": round(average_order_value, 2),
        "purchase_frequency": round(purchase_frequency, 2),
        "customer_lifetime": round(customer_lifetime, 2),
        "ltv": round(ltv, 2),
    }
