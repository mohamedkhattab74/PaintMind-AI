from urllib.parse import urlparse
from src.catalog import products, demo_prices


def test_catalog_provenance_and_empty_fields():
    catalog = products()
    assert len(catalog) >= 5
    assert all(urlparse(p["source_url"]).hostname == "www.jotun.com" for p in catalog)
    assert all(p["verification"].startswith("official") for p in catalog)
    assert next(p for p in catalog if p["product_id"] == "JOT-ETER")["coverage_min_m2_per_l"] == ""


def test_prices_are_separate_and_synthetic():
    ids = {p["product_id"] for p in products()}
    assert all(p["product_id"] in ids and p["price_type"] == "synthetic demonstration price"
               for p in demo_prices())


def test_no_undeclared_csv_columns():
    assert all(None not in product for product in products())
