"""Read only, validated access to the original product dataset."""
import csv
from .config import DATA


def products():
    with (DATA / "products.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len({row["product_id"] for row in rows}) != len(rows):
        raise ValueError("Duplicate product ID")
    return rows


def demo_prices():
    with (DATA / "demo_prices.csv").open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def product_by_id(product_id):
    return next((p for p in products() if p["product_id"] == product_id), None)
