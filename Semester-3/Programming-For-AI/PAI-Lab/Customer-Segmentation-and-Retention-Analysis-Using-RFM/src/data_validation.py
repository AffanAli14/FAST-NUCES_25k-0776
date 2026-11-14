def clean_order_headers(orders):
    cleaned = orders.copy()

    cleaned["payment_method"] = cleaned["payment_method"].replace({
        "credit card": "Credit Card",
        "debit card": "Debit Card",
        "paypal": "PayPal",
        "apple pay": "Apple Pay",
        "cash on delivery": "Cash on Delivery",
        "google pay": "Google Pay"
    })

    return cleaned.drop_duplicates()

def validate_order_headers(orders):
    if orders["order_id"].isna().any():
        raise ValueError("Missing order IDs found")

    if orders["order_id"].duplicated().any():
        raise ValueError("Duplicate order IDs found")

    return True