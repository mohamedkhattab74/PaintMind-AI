import math
import pytest
from src.tools import (gross_wall_area, openings_area, net_wall_area, paint_litres,
                       quantity_range, package_plan, budget_status, compare_products)
from src.catalog import products


def test_room_geometry_and_openings():
    assert gross_wall_area(4, 5, 3) == 54
    assert openings_area([(0.9, 2, 1), (1.2, 1, 2)]) == pytest.approx(4.2)
    assert net_wall_area(54, 4.2) == pytest.approx(49.8)


@pytest.mark.parametrize("dimensions", [(0, 5, 3), (-1, 5, 3), (math.inf, 5, 3), (4, float('nan'), 3)])
def test_invalid_dimensions(dimensions):
    with pytest.raises(ValueError):
        gross_wall_area(*dimensions)


@pytest.mark.parametrize("openings", [-1, 54, 55])
def test_invalid_opening_area(openings):
    with pytest.raises(ValueError):
        net_wall_area(54, openings)


def test_quantities_are_per_coat_and_conservative():
    assert paint_litres(54, 2, 9) == 12
    result = quantity_range(54, 2, 7.6, 12.7)
    assert result["conservative_l"] == pytest.approx(108 / 7.6)
    assert result["optimistic_l"] == pytest.approx(108 / 12.7)
    assert result["conservative_l"] > result["optimistic_l"]


@pytest.mark.parametrize("area,coats,coverage", [(0,2,8),(10,0,8),(10,1,0),(10,1,-1),(10,1,float('nan'))])
def test_invalid_quantity_inputs(area, coats, coverage):
    with pytest.raises(ValueError):
        paint_litres(area, coats, coverage)


def test_package_plan_and_budget():
    result = package_plan(14.22, [1, 3, 10], {1: 350, 3: 900, 10: 2650})
    assert result["purchased_l"] >= 14.22
    assert sum(float(size) * count for size, count in result["packages"].items()) == result["purchased_l"]
    assert result["estimated_cost_egp"] == sum({1.0:350,3.0:900,10.0:2650}[float(k)]*v for k,v in result["packages"].items())
    assert budget_status(result["estimated_cost_egp"], 3000) == "over budget"


def test_no_prices_does_not_claim_cost():
    result = package_plan(3.1, [1, 3])
    assert result["purchased_l"] == 4
    assert result["estimated_cost_egp"] is None
    assert budget_status(None, 3000) == "unknown"


def test_comparison_marks_unknown_specifications():
    first, second = products()[:2]
    comparison = compare_products(first, second)
    assert comparison["coverage_min_m2_per_l"][second["name"]] == "unverified"
    assert comparison["coverage_min_m2_per_l"][first["name"]] == "7.6"
    with pytest.raises(ValueError):
        compare_products(first, first)
