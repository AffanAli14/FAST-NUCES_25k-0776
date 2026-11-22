"""
Generates a rich, realistic e-commerce dataset for RFM + exploratory analysis.
Store: "Hearth & Co." - an online home & lifestyle shop. Period: Oct 2024 - Sep 2026.
"""
import numpy as np, pandas as pd
rng = np.random.default_rng(7)

START, END = pd.Timestamp("2024-10-01"), pd.Timestamp("2026-09-30")
all_days = pd.date_range(START, END, freq="D")

# ---------------- PRODUCTS ----------------
catalog = {
    "Kitchen":     [("Ceramic Coffee Mug", 9), ("French Press", 26), ("Bamboo Cutting Board", 16), ("Chef Knife", 42),
                    ("Cast Iron Skillet", 38), ("Spice Rack Set", 24), ("Glass Storage Jars (6)", 21)],
    "Home Decor":  [("Scented Candle", 14), ("Linen Throw Pillow", 22), ("Minimal Wall Clock", 32), ("Photo Frame Set", 18),
                    ("Indoor Plant Pot", 15), ("Woven Wall Hanging", 28), ("Table Lamp", 49)],
    "Bath":        [("Turkish Bath Towel", 19), ("Memory Foam Bath Mat", 17), ("Soap Dispenser", 12),
                    ("Bamboo Bath Caddy", 27), ("Essential Oil Diffuser", 34)],
    "Bedding":     [("Cotton Sheet Set", 59), ("Weighted Blanket", 89), ("Silk Pillowcase", 29), ("Down Duvet", 119)],
    "Stationery":  [("Dotted Notebook A5", 7), ("Gel Pen Set", 8), ("Desk Organizer", 21), ("Weekly Planner", 15),
                    ("Leather Journal", 25)],
    "Fitness":     [("Yoga Mat", 29), ("Steel Water Bottle", 15), ("Resistance Bands", 18), ("Foam Roller", 23),
                    ("Adjustable Dumbbells", 95)],
    "Electronics": [("LED Desk Lamp", 36), ("Wireless Charger", 24), ("Bluetooth Speaker", 49),
                    ("Smart Plug (2-pack)", 22), ("Noise-Cancel Earbuds", 79)],
}
brands = ["Hearth&Co", "Nordvik", "Kinfolk Home", "Urbane", "PureForm", "Lumen"]
prod_rows, pid = [], 1
for cat, items in catalog.items():
    for name, price in items:
        margin = rng.uniform(0.35, 0.6)
        prod_rows.append([f"P{pid:03d}", name, cat, rng.choice(brands), float(price),
                          round(price * (1 - margin), 2)])
        pid += 1
products = pd.DataFrame(prod_rows, columns=["product_id", "product_name", "category", "brand", "list_price", "unit_cost"])

# Category preference by age group (hidden insight #1)
cat_names = list(catalog)
age_pref = {
    "18-24": [1.0, 1.2, 0.8, 0.6, 1.6, 1.4, 1.8],
    "25-34": [1.2, 1.4, 1.0, 1.0, 1.0, 1.5, 1.4],
    "35-44": [1.6, 1.3, 1.2, 1.5, 0.8, 1.0, 1.0],
    "45-54": [1.6, 1.2, 1.4, 1.6, 0.7, 0.7, 0.8],
    "55+":   [1.4, 1.1, 1.5, 1.7, 0.8, 0.5, 0.6],
}

# ---------------- CUSTOMERS ----------------
N = 1800
cities = [("New York", "USA"), ("Los Angeles", "USA"), ("Chicago", "USA"), ("Houston", "USA"), ("Seattle", "USA"),
          ("Austin", "USA"), ("London", "UK"), ("Manchester", "UK"), ("Toronto", "Canada"), ("Vancouver", "Canada"),
          ("Sydney", "Australia"), ("Melbourne", "Australia"), ("Berlin", "Germany"), ("Dubai", "UAE")]
city_p = np.array([14, 10, 7, 5, 5, 4, 12, 4, 8, 4, 7, 4, 6, 10], float); city_p /= city_p.sum()
channels = ["Organic Search", "Instagram", "Facebook Ads", "TikTok", "Referral", "Email Newsletter", "Google Ads"]
chan_p = [0.24, 0.18, 0.14, 0.12, 0.10, 0.08, 0.14]
# Retention strength by channel (hidden insight #2: Referral & Email retain best, TikTok worst)
chan_loyal = {"Organic Search": 1.0, "Instagram": 0.8, "Facebook Ads": 0.7, "TikTok": 0.45,
              "Referral": 1.6, "Email Newsletter": 1.4, "Google Ads": 0.85}
age_groups = list(age_pref); age_p = [0.16, 0.32, 0.25, 0.16, 0.11]
first_names = ["Ava","Liam","Noah","Emma","Olivia","Mia","Ethan","Lucas","Sophia","Amelia","Zara","Omar","Aisha","Hassan",
               "Leo","Chloe","Isla","Ryan","Maya","Daniel","Sara","Ali","Hannah","Jack","Grace","Yusuf","Nora","Adam",
               "Lily","Ella","Arjun","Priya","Mateo","Lena","Jonas","Fatima","Ben","Ruby","Kai","Elena"]
last_names = ["Smith","Johnson","Brown","Khan","Patel","Garcia","Miller","Wilson","Taylor","Anderson","Thomas","Lee",
              "Martin","Clark","Lewis","Walker","Hall","Young","King","Wright","Ahmed","Schmidt","Rossi","Nguyen","Chen"]

cust_rows, behaviours = [], []
for i in range(1, N + 1):
    city, country = cities[rng.choice(len(cities), p=city_p)]
    ch = rng.choice(channels, p=chan_p)
    ag = rng.choice(age_groups, p=age_p)
    lo, hi = {"18-24": (18, 24), "25-34": (25, 34), "35-44": (35, 44), "45-54": (45, 54), "55+": (55, 72)}[ag]
    # signup date: business grows over time (more signups later)
    w = np.linspace(0.6, 1.5, len(all_days)); w /= w.sum()
    signup = all_days[rng.choice(len(all_days), p=w)]
    # behaviour type, nudged by channel quality
    base = np.array([0.12, 0.22, 0.20, 0.30, 0.16])  # champion, loyal, at_risk, one_time, hibernating
    q = chan_loyal[ch]
    adj = base * np.array([q, q, 1, 1 / q, 1]); adj /= adj.sum()
    beh = rng.choice(["champion", "loyal", "at_risk", "one_time", "hibernating"], p=adj)
    gender = rng.choice(["Female", "Male", "Non-binary", None], p=[0.56, 0.38, 0.03, 0.03])
    newsletter = bool(rng.random() < (0.75 if ch == "Email Newsletter" else 0.35))
    cust_rows.append([f"C{i:05d}", f"{rng.choice(first_names)} {rng.choice(last_names)}", gender,
                      int(rng.integers(lo, hi + 1)), ag, city, country, ch, signup.date(), newsletter])
    behaviours.append(beh)
customers = pd.DataFrame(cust_rows, columns=["customer_id", "customer_name", "gender", "age", "age_group", "city",
                                             "country", "acquisition_channel", "signup_date", "newsletter_opt_in"])

# ---------------- ORDERS ----------------
def season_weight(d):
    w = 1.0
    if d.month == 11: w *= 1.6
    if d.month == 12: w *= 1.9 if d.day < 22 else 1.2
    if d.month in (1, 2): w *= 0.75
    if d.month in (6, 7): w *= 0.9
    # Black Friday / Cyber Monday spike
    bf = {2024: pd.Timestamp("2024-11-29"), 2025: pd.Timestamp("2025-11-28")}.get(d.year)
    if bf is not None and 0 <= (d - bf).days <= 3: w *= 3.5
    if d.day_of_week >= 5: w *= 1.15
    return w
day_w = np.array([season_weight(d) for d in all_days])

promos = {  # coupon -> discount %
    "WELCOME10": 10, "BFCM25": 25, "SPRING15": 15, "LOYAL20": 20, "FREESHIP": 0, "SUMMER10": 10,
}
payments = ["Credit Card", "Debit Card", "PayPal", "Apple Pay", "Google Pay", "Cash on Delivery"]
pay_p = [0.38, 0.17, 0.18, 0.13, 0.07, 0.07]

order_rows, item_rows = [], []
by_cat = {c: [r for _, r in g.iterrows()] for c, g in products.groupby('category')}
order_no = 500000
HOUR_P = np.array([1,1,1,1,1,1,2,3,4,5,5,6,7,6,5,5,5,6,7,8,9,8,5,3], float); HOUR_P /= HOUR_P.sum()
end_idx = len(all_days) - 1
for (cid, signup, ag, ch, country), beh in zip(customers[["customer_id", "signup_date", "age_group",
                                                       "acquisition_channel", "country"]].values, behaviours):
    s = (pd.Timestamp(signup) - START).days
    span = end_idx - s
    if beh == "champion":
        n = rng.integers(10, 30); last = end_idx - rng.integers(0, 25)
    elif beh == "loyal":
        n = rng.integers(4, 11); last = end_idx - rng.integers(0, 90)
    elif beh == "at_risk":
        n = rng.integers(3, 10); last = s + int(span * rng.uniform(0.35, 0.7)); last = min(last, end_idx - 150)
    elif beh == "hibernating":
        n = rng.integers(2, 4); last = s + int(span * rng.uniform(0.2, 0.6)); last = min(last, end_idx - 200)
    else:
        n = 1; last = s
    last = max(last, s)
    # pick order days within [s, last] using seasonal weights
    idx = np.arange(s, last + 1)
    p = day_w[idx] / day_w[idx].sum()
    n = min(n, len(idx))
    days = np.sort(rng.choice(idx, size=n, replace=len(idx) < n, p=p))
    days[0] = s  # first order on signup day

    pref = np.array(age_pref[ag]); pref = pref / pref.sum()
    for k, d in enumerate(days):
        order_no += 1
        odate = all_days[d] + pd.Timedelta(hours=int(rng.choice(24, p=HOUR_P)), minutes=int(rng.integers(0, 60)))
        device = rng.choice(["Mobile App", "Mobile Web", "Desktop"],
                            p=[0.45, 0.30, 0.25] if ag in ("18-24", "25-34") else [0.25, 0.25, 0.50])
        # coupon logic
        coupon = None
        if k == 0 and rng.random() < 0.45: coupon = "WELCOME10"
        elif all_days[d].month == 11 and all_days[d].day >= 25 and rng.random() < 0.7: coupon = "BFCM25"
        elif all_days[d].month in (3, 4) and rng.random() < 0.25: coupon = "SPRING15"
        elif all_days[d].month in (6, 7) and rng.random() < 0.2: coupon = "SUMMER10"
        elif beh in ("champion", "loyal") and k > 3 and rng.random() < 0.15: coupon = "LOYAL20"
        elif rng.random() < 0.05: coupon = "FREESHIP"
        disc = promos.get(coupon, 0)

        # line items
        n_items = int(rng.choice([1, 2, 3, 4, 5], p=[0.42, 0.28, 0.16, 0.09, 0.05]))
        cats = rng.choice(cat_names, size=n_items, p=pref)
        subtotal = 0.0
        lines = []
        for c in cats:
            prod = by_cat[c][rng.integers(len(by_cat[c]))]
            qty = int(rng.choice([1, 1, 1, 2, 2, 3, 4]))
            # prices rose ~6% in 2026 (hidden insight #4)
            price = round(prod.list_price * (1.06 if all_days[d].year == 2026 else 1.0), 2)
            lines.append((prod.product_id, prod.product_name, c, qty, price))
            subtotal += qty * price
        discount_amt = round(subtotal * disc / 100, 2)
        shipping = 0.0 if (subtotal >= 75 or coupon == "FREESHIP") else (6.99 if country in ("USA", "UK") else 12.99)

        # fulfilment: late delivery & low ratings increase churn for at_risk (hidden insight #3)
        base_del = {"USA": 3, "UK": 3, "Canada": 5, "Germany": 5, "Australia": 7, "UAE": 6}[country]
        late_prone = beh == "at_risk" and k >= n - 2
        delivery = int(base_del + rng.poisson(6 if late_prone else 1.2))
        status = rng.choice(["Delivered", "Returned", "Cancelled"], p=[0.90, 0.06, 0.04])
        if late_prone and status == "Delivered" and rng.random() < 0.15: status = "Returned"
        if status == "Cancelled":
            delivery_val, rating = np.nan, np.nan
        else:
            delivery_val = delivery
            if rng.random() < 0.55:
                mu = 4.4 - 0.25 * max(0, delivery - base_del - 2) - (1.0 if status == "Returned" else 0)
                rating = int(np.clip(round(rng.normal(mu, 0.7)), 1, 5))
            else:
                rating = np.nan
        order_rows.append([f"ORD-{order_no}", cid, odate, device, rng.choice(payments, p=pay_p), coupon, disc,
                           round(subtotal, 2), discount_amt, shipping,
                           round(subtotal - discount_amt + shipping, 2), status, delivery_val, rating])
        for j, (p_id, pname, c, qty, price) in enumerate(lines, 1):
            item_rows.append([f"ORD-{order_no}", j, p_id, qty, price])

orders = pd.DataFrame(order_rows, columns=["order_id", "customer_id", "order_datetime", "device", "payment_method",
                                           "coupon_code", "discount_pct", "subtotal", "discount_amount",
                                           "shipping_fee", "order_total", "order_status", "delivery_days",
                                           "customer_rating"])
items = pd.DataFrame(item_rows, columns=["order_id", "line_no", "product_id", "quantity", "unit_price"])

# ---------------- REALISTIC MESSINESS (for cleaning practice) ----------------
orders = orders.sort_values("order_datetime").reset_index(drop=True)
# a few duplicated order rows (double-logged)
orders = pd.concat([orders, orders.sample(30, random_state=3)]).sort_values("order_datetime").reset_index(drop=True)
# inconsistent text in payment method / city
m = orders.sample(frac=0.02, random_state=4).index
orders.loc[m, "payment_method"] = orders.loc[m, "payment_method"].str.lower()
m = customers.sample(frac=0.02, random_state=5).index
customers.loc[m, "city"] = customers.loc[m, "city"].str.upper() + " "
# some missing ages
customers.loc[customers.sample(frac=0.03, random_state=6).index, ["age", "age_group"]] = np.nan

orders["order_datetime"] = orders["order_datetime"].dt.strftime("%Y-%m-%d %H:%M")

# ---------------- FLAT, BEGINNER-FRIENDLY FILE ----------------
flat = (items.merge(orders.drop_duplicates("order_id"), on="order_id")
             .merge(products.drop(columns="list_price"), on="product_id")
             .merge(customers, on="customer_id"))
flat["line_revenue"] = (flat.quantity * flat.unit_price * (1 - flat.discount_pct / 100)).round(2)
flat["line_profit"] = (flat.line_revenue - flat.quantity * flat.unit_cost).round(2)
flat = flat[["order_id", "line_no", "order_datetime", "customer_id", "customer_name", "gender", "age", "age_group",
             "city", "country", "acquisition_channel", "signup_date", "newsletter_opt_in", "product_id",
             "product_name", "category", "brand", "quantity", "unit_price", "unit_cost", "discount_pct",
             "coupon_code", "line_revenue", "line_profit", "shipping_fee", "order_total", "device",
             "payment_method", "order_status", "delivery_days", "customer_rating"]]
flat = flat.sort_values(["order_datetime", "order_id", "line_no"])


import os

outputs = {
    "data/raw/customers.csv": customers,
    "data/raw/orders.csv": orders,
    "data/raw/order_items.csv": items,
    "data/raw/products.csv": products,
    "data/processed/hearth_co_sales_flat.csv": flat
}

for path in outputs:
    if os.path.exists(path):
        raise FileExistsError(f"File already exists: {path}")

for path, dataframe in outputs.items():
    os.makedirs(os.path.dirname(path), exist_ok=True)
    dataframe.to_csv(path, index=False)


print("flat:", flat.shape, "| customers:", customers.shape, "| orders:", orders.shape,
      "| items:", items.shape, "| products:", products.shape)
print(pd.Series(behaviours).value_counts())
