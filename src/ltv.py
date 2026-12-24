def calculate_ltv(average_order_value, purchase_frequency, customer_lifetime):
    if average_order_value < 0 or purchase_frequency < 0 or customer_lifetime < 0:
        raise ValueError("Значения не могут быть отрицательными")
    return average_order_value * purchase_frequency * customer_lifetime
