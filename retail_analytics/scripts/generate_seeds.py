"""Generate small, deterministic synthetic retail seed files for the dbt demo.

Usage: python scripts/generate_seeds.py  (writes CSVs into ../seeds)
All data is synthetic. Re-running produces identical files (fixed random seed).
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(42)
OUT = Path(__file__).resolve().parent.parent / "seeds"
OUT.mkdir(exist_ok=True)

stores = [
    (1, "Downtown Flagship", "Indianapolis", "IN", "store", "2019-03-01"),
    (2, "Northside Mall", "Indianapolis", "IN", "store", "2020-06-15"),
    (3, "Lakefront", "Chicago", "IL", "store", "2018-09-01"),
    (4, "River North", "Chicago", "IL", "store", "2021-04-10"),
    (5, "Short North", "Columbus", "OH", "store", "2022-02-20"),
    (6, "Web Store", "Online", "NA", "online", "2018-01-01"),
]
with open(OUT / "raw_stores.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["store_id", "store_name", "city", "state", "channel", "opened_on"])
    w.writerows(stores)

categories = {
    "Outerwear": (60, 220),
    "Knitwear": (30, 120),
    "Denim": (40, 110),
    "Footwear": (50, 180),
    "Accessories": (10, 60),
}
products = []
pid = 100
for cat, (lo, hi) in categories.items():
    for i in range(8):
        pid += 1
        price = round(random.uniform(lo, hi), 2)
        cost = round(price * random.uniform(0.35, 0.6), 2)
        products.append((pid, f"{cat} item {i + 1:02d}", cat, f"OPT-{pid}", price, cost))
with open(OUT / "raw_products.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["product_id", "product_name", "category", "option_id", "list_price", "unit_cost"])
    w.writerows(products)

orders, items = [], []
oid, line = 10000, 0
start = date(2025, 1, 1)
for d in range(365):
    day = start + timedelta(days=d)
    weekend = day.weekday() >= 5
    seasonal = 1.4 if day.month in (11, 12) else 1.0
    for store in stores:
        n_orders = int(random.randint(2, 5) * seasonal * (1.3 if weekend else 1.0))
        for _ in range(n_orders):
            oid += 1
            status = random.choices(["completed", "returned", "cancelled"], [0.88, 0.08, 0.04])[0]
            orders.append((oid, store[0], f"C{random.randint(1, 900):04d}", day.isoformat(), status))
            for _ in range(random.randint(1, 3)):
                line += 1
                p = random.choice(products)
                discount = random.choice([0, 0, 0, 0.1, 0.2, 0.3])
                items.append((line, oid, p[0], random.randint(1, 3), round(p[4] * (1 - discount), 2)))

with open(OUT / "raw_orders.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["order_id", "store_id", "customer_id", "order_date", "status"])
    w.writerows(orders)
with open(OUT / "raw_order_items.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["order_item_id", "order_id", "product_id", "quantity", "unit_price"])
    w.writerows(items)
print(f"{len(stores)} stores, {len(products)} products, {len(orders)} orders, {len(items)} order items")
