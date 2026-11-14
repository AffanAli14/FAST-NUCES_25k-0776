import pandas as pd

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

def prepare_rfm_orders(orders, customers, snapshot_date="2026-10-01"):
    cleaned = clean_order_headers(orders)
    validate_order_headers(cleaned)

    delivered = cleaned.loc[
        cleaned["order_status"] == "Delivered"
    ].copy()

    delivered["order_datetime"] = pd.to_datetime(
        delivered["order_datetime"], errors="coerce"
    )

    delivered["net_product_revenue"] = (
        delivered["subtotal"] - delivered["discount_amount"]
    ).round(2)

    result = delivered[
        ["order_id", "customer_id", "order_datetime",
         "net_product_revenue"]
    ].copy()

    if result.isna().any().any():
        raise ValueError("Missing RFM transaction values")

    if (~result["customer_id"].isin(customers["customer_id"])).any():
        raise ValueError("Unknown customer IDs found")

    if (result["net_product_revenue"] <= 0).any():
        raise ValueError("Invalid product revenue found")

    cutoff = pd.Timestamp(snapshot_date) + pd.Timedelta(days=1)

    if (result["order_datetime"] >= cutoff).any():
        raise ValueError("Orders after snapshot date found")

    return result