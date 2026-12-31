import pytest
from src.schemas import EXTRACTION_PARSER, validate_extraction


def test_structured_parser_validates_fields():
    raw = '{"intent":"calculate","length_m":4,"width_m":5,"height_m":3,"openings_m2":null,"budget_egp":3000,"use":"interior","finish":null,"color":null,"washable":true,"coats":2,"product_names":[]}'
    assert validate_extraction(EXTRACTION_PARSER.parse(raw))["length_m"] == 4


def test_invalid_intent_is_rejected():
    with pytest.raises(ValueError):
        validate_extraction({"intent": "purchase", "use": None, "product_names": [],
                             **{key: None for key in ("length_m","width_m","height_m","openings_m2","budget_egp","coats")}})


def test_null_product_names_normalize_to_empty():
    value = {"intent": "recommend", "use": None, "product_names": None,
             **{key: None for key in ("length_m","width_m","height_m","openings_m2","budget_egp","coats")}}
    assert validate_extraction(value)["product_names"] == []


def test_generic_paint_is_not_a_finish():
    value = {"intent": "recommend", "use": "interior", "finish": "paint", "product_names": [],
             **{key: None for key in ("length_m","width_m","height_m","openings_m2","budget_egp","coats")}}
    assert validate_extraction(value)["finish"] is None
