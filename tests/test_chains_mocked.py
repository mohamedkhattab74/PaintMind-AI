"""Mocked chain checks; these are not evidence of local-model quality."""
import pytest
from langchain_core.documents import Document
from langchain_core.language_models.fake import FakeListLLM
from src.chains import respond
from src.memory import new_conversation


class FakeStore:
    def similarity_search(self, question, k):
        return [Document(page_content="Fenomastic Wonderwall verified record",
                         metadata={"product_id": "JOT-WON", "source": "official-source",
                                   "title": "Wonderwall TDS", "section": "pp. 1-3"})]


EXTRACT = '{"intent":"recommend","length_m":4,"width_m":5,"height_m":3,"openings_m2":null,"budget_egp":3000,"use":"interior","finish":null,"color":"beige","washable":true,"coats":2,"product_names":[]}'
ANSWER = '{"customer_intent":"Paint a bedroom","recommendation_reasons":["invented magic specification"],"application_instructions":"invented instruction","assumptions":"invented stock","follow_up_question":"What is the total door and window area?"}'


def test_mocked_chain_uses_tools_and_discards_unsourced_prose():
    state = new_conversation()
    result = respond("4 x 5 room, 3m high, budget 3000 EGP", state, FakeStore(), FakeListLLM(responses=[EXTRACT, ANSWER]))
    assert result["estimated_paintable_area_m2"] == 54
    assert result["recommended_products"][0]["estimate"]["estimated_cost_egp"] == 4250
    assert result["recommended_products"][0]["estimate"]["budget_status"] == "over budget"
    assert "invented" not in str(result)
    assert result["retrieved_references"][0]["title"] == "Technical Data Sheet - Fenomastic Wonderwall"
    assert result["assumptions"] == ["Opening area assumed 0 m²; supply door/window dimensions for a better estimate"]


def test_invalid_mocked_extraction_fails_clearly():
    with pytest.raises(ValueError, match="Could not parse customer requirements"):
        respond("hi", new_conversation(), FakeStore(), FakeListLLM(responses=["not JSON"]))


def test_mocked_follow_up_remembers_dimensions():
    second = '{"intent":"recommend","length_m":null,"width_m":null,"height_m":null,"openings_m2":3,"budget_egp":null,"use":null,"finish":null,"color":null,"washable":null,"coats":null,"product_names":[]}'
    state = new_conversation()
    llm = FakeListLLM(responses=[EXTRACT, second])
    respond("Room is 4 by 5 by 3, budget 3000 EGP", state, FakeStore(), llm)
    follow_up = respond("Openings total 3 square metres", state, FakeStore(), llm)
    assert follow_up["estimated_paintable_area_m2"] == 51
    assert follow_up["requirements"]["budget_egp"] == 3000


def test_mocked_unknown_product_has_no_recommendation():
    unknown = EXTRACT.replace('"product_names":[]', '"product_names":["Unknown Paint"]')
    result = respond("Unknown Paint", new_conversation(), FakeStore(), FakeListLLM(responses=[unknown, ANSWER]))
    assert result["recommended_products"] == []
