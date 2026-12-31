"""Deterministic calculations. Dimensions are metres, coverage is m²/L."""
from math import ceil, isfinite


def positive(value, name):
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a number") from exc
    if not isfinite(result) or result <= 0:
        raise ValueError(f"{name} must be finite and greater than zero")
    return result


def nonnegative(value, name):
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a number") from exc
    if not isfinite(result) or result < 0:
        raise ValueError(f"{name} must be finite and nonnegative")
    return result


def gross_wall_area(length_m, width_m, height_m):
    return 2 * (positive(length_m, "length") + positive(width_m, "width")) * positive(height_m, "height")


def openings_area(openings):
    """Openings are (width_m, height_m, count) triples."""
    total = 0.0
    for width, height, count in openings:
        count_value = nonnegative(count, "opening count")
        if int(count_value) != count_value:
            raise ValueError("opening count must be an integer")
        total += positive(width, "opening width") * positive(height, "opening height") * int(count_value)
    return total


def net_wall_area(gross_m2, opening_m2):
    gross = positive(gross_m2, "gross area")
    openings = nonnegative(opening_m2, "opening area")
    if openings >= gross:
        raise ValueError("openings must be smaller than gross wall area")
    return gross - openings


def paint_litres(area_m2, coats, coverage_m2_per_l):
    coat_count = positive(coats, "coats")
    if int(coat_count) != coat_count:
        raise ValueError("coats must be an integer")
    return positive(area_m2, "area") * coat_count / positive(coverage_m2_per_l, "coverage")


def quantity_range(area_m2, coats, minimum_coverage, maximum_coverage):
    low = positive(minimum_coverage, "minimum coverage")
    high = positive(maximum_coverage, "maximum coverage")
    if low > high:
        raise ValueError("coverage range is reversed")
    return {"optimistic_l": paint_litres(area_m2, coats, high),
            "conservative_l": paint_litres(area_m2, coats, low)}


def package_plan(required_l, sizes_l, prices=None):
    """Least-cost covering plan when all prices known, otherwise least surplus then cans."""
    required = positive(required_l, "required litres")
    sizes = sorted({positive(size, "package size") for size in sizes_l})
    if not sizes:
        raise ValueError("At least one package size is required")
    if len(sizes) > 12 or required > 10000:
        raise ValueError("Package problem exceeds supported range")
    price_map = {float(k): nonnegative(v, "price") for k, v in (prices or {}).items()}
    priced = bool(price_map) and all(size in price_map for size in sizes)
    # Enumerate bounded counts. The largest-can only solution is a finite upper bound.
    best = None
    def visit(index, total, counts):
        nonlocal best
        if total >= required or index == len(sizes):
            if total < required:
                return
            cost = sum(counts.get(size, 0) * price_map[size] for size in sizes) if priced else None
            key = (cost, total - required, sum(counts.values())) if priced else (total - required, sum(counts.values()))
            if best is None or key < best[0]:
                best = (key, dict(counts), total, cost)
            return
        size = sizes[index]
        for count in range(ceil(max(required-total, 0) / size) + 1):
            counts[size] = count
            visit(index + 1, total + count * size, counts)
        counts.pop(size, None)
    visit(0, 0, {})
    if best is None:
        raise ValueError("No package plan available")
    return {"packages": {str(k): v for k, v in best[1].items() if v},
            "purchased_l": best[2], "surplus_l": best[2] - required,
            "estimated_cost_egp": best[3], "price_type": "synthetic demonstration price" if priced else None}


def budget_status(estimated_cost, budget):
    if estimated_cost is None or budget is None:
        return "unknown"
    return "within budget" if nonnegative(estimated_cost, "cost") <= nonnegative(budget, "budget") else "over budget"


def compare_products(first, second):
    """Compare only catalog fields; missing values are explicitly unverified."""
    if first["product_id"] == second["product_id"]:
        raise ValueError("Choose two different products")
    fields = ("use", "surfaces", "finish", "washable", "coverage_min_m2_per_l",
              "coverage_max_m2_per_l", "coats", "packages_l", "features")
    return {field: {first["name"]: first[field] or "unverified",
                    second["name"]: second[field] or "unverified"} for field in fields}
