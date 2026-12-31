"""Taught LangChain structured parser with final validation."""
import json
import re
from math import isfinite
from langchain_classic.output_parsers import ResponseSchema, StructuredOutputParser


def parser_for(fields):
    return StructuredOutputParser.from_response_schemas(
        [ResponseSchema(name=name, description=description) for name, description in fields])


EXTRACTION_PARSER = parser_for([
    ("intent", "recommend, compare, calculate or question"),
    ("length_m", "number or null"), ("width_m", "number or null"),
    ("height_m", "number or null"), ("openings_m2", "number or null"),
    ("budget_egp", "number or null"), ("use", "interior, exterior or null"),
    ("finish", "string or null"), ("color", "string or null"),
    ("washable", "boolean or null"), ("coats", "integer or null"),
    ("product_names", "list of product names")])

ANSWER_PARSER = parser_for([
    ("customer_intent", "string"), ("recommendation_reasons", "list of strings"),
    ("application_instructions", "string or null"), ("assumptions", "string or null"),
    ("follow_up_question", "string or null")])


def parse_extraction(raw):
    """Fill omitted optional fields before applying the course parser."""
    text = raw.strip()
    if text.startswith('```'):
        text = re.sub(r'^```(?:json)?\s*|\s*```$', '', text, flags=re.I)
    obj = json.loads(text)
    if not isinstance(obj, dict):
        raise ValueError('Extraction must be a JSON object')
    defaults = {key: None for key in ('length_m', 'width_m', 'height_m', 'openings_m2',
                                      'budget_egp', 'use', 'finish', 'color', 'washable', 'coats')}
    defaults.update({'intent': 'question', 'product_names': []})
    defaults.update(obj)
    for field in ('length_m', 'width_m', 'height_m', 'openings_m2', 'budget_egp', 'coats'):
        value = defaults[field]
        if isinstance(value, str):
            try:
                defaults[field] = float(value.strip())
            except ValueError:
                defaults[field] = None
    return EXTRACTION_PARSER.parse(json.dumps(defaults, ensure_ascii=False))


def validate_extraction(value):
    if value["intent"] not in {"recommend", "compare", "calculate", "question"}:
        raise ValueError("Invalid intent")
    if value["use"] not in {"interior", "exterior", None}:
        raise ValueError("Invalid use")
    finish = value.get("finish")
    if isinstance(finish, str):
        finish = finish.lower().strip()
        value["finish"] = next((term for term in ("matt", "silk", "gloss") if term in finish), None)
    elif finish is not None:
        value["finish"] = None
    if value["product_names"] is None:
        value["product_names"] = []
    if not isinstance(value["product_names"], list):
        raise ValueError("product_names must be a list")
    for field in ("length_m", "width_m", "height_m", "openings_m2", "budget_egp", "coats"):
        number = value[field]
        if number is not None and (not isinstance(number, (int, float)) or isinstance(number, bool) or not isfinite(number)):
            raise ValueError(f"{field} must be numeric or null")
    return value


def validate_answer(value):
    if not isinstance(value["customer_intent"], str):
        raise ValueError("customer_intent must be a string")
    if not isinstance(value["recommendation_reasons"], list):
        raise ValueError("recommendation_reasons must be a list")
    return value
