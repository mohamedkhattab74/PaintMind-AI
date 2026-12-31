"""Regression tests for normalization and deterministic pipeline behavior."""
import pytest
from langchain_core.language_models.fake import FakeListLLM
from langchain_core.documents import Document
from src.normalization import explicit_facts, match_products, normalize
from src.chains import respond, follow_up, _candidate_products
from src.memory import new_conversation, reset_conversation
from src.catalog import products
from src.schemas import parse_extraction
from test_chains_mocked import FakeStore, EXTRACT, ANSWER


def test_named_product_is_not_color_or_washability():
    facts = explicit_facts('Two coats of Jotun Fenomastic Wonderwall',
                           {'product_names': ['Jotun Fenomastic Wonderwall'],
                            'color': 'Jotun Fenomastic Wonderwall', 'washable': True})
    assert facts['product_names'] == ['Fenomastic Wonderwall']
    assert facts['color'] is None and facts['washable'] is None
    assert facts['coats'] == 2


@pytest.mark.parametrize('text', ['WONDERWALL', 'Fenomastic Wonderwall', 'Jotun Fenomastic Wonderwall', 'فينوماستك وندروول'])
def test_product_aliases(text):
    assert match_products(text) == ['Fenomastic Wonderwall']


def test_arabic_zero_and_digits():
    facts = explicit_facts('أوضة ٤ في ٥ متر وارتفاع الحوائط ٣ متر، مفيش فتحات، وشين، الميزانية ٣٠٠٠ جنيه',
                           {'product_names': ['Paint'], 'color': 'white', 'washable': True})
    assert normalize('٤') == '4'
    assert [facts[k] for k in ('length_m', 'width_m', 'height_m', 'openings_m2', 'coats', 'budget_egp')] == [4, 5, 3, 0, 2, 3000]
    assert facts['product_names'] == [] and facts['color'] is None and facts['washable'] is None


def test_named_product_survives_conflicting_filter_and_missing_retrieval():
    doc = Document(page_content='other', metadata={'product_id': 'JOT-MPC'})
    matches = _candidate_products([doc], {'product_names': ['Majestic Pure Color'], 'use': 'exterior'})
    assert matches[0]['product_id'] == 'JOT-MPC'
    extract = EXTRACT.replace('"product_names":[]', '"product_names":["Jotun Fenomastic Wonderwall"]')
    result = respond('4 by 5 room, 3 meters high, no openings, two coats of Jotun Fenomastic Wonderwall, budget 3000',
                     new_conversation(), FakeStore(), FakeListLLM(responses=[extract, ANSWER]))
    estimate = result['recommended_products'][0]['estimate']
    assert estimate['estimated_cost_egp'] == 4250
    assert estimate['budget_difference_egp'] == 1250
    assert result['follow_up_question'] is None
    assert result['requirements']['openings_m2'] == 0


def test_memory_updates_and_reset():
    state = new_conversation()
    model = FakeListLLM(responses=[EXTRACT, ANSWER])
    respond('4 by 5 room, 3 meters high, no openings, two coats of Wonderwall, budget 3000', state, FakeStore(), model)
    result = respond('Increase my budget to 5000 EGP', state, FakeStore(), model)
    assert result['requirements']['budget_egp'] == 5000
    assert result['requirements']['length_m'] == 4
    assert result['recommended_products'][0]['estimate']['budget_status'] == 'within budget'
    reset_conversation(state)
    assert not state['requirements'] and not state['history']


def test_followup_only_asks_for_missing_dimensions():
    assert follow_up('calculate', [], [], {}) is None
    assert 'height' in follow_up('calculate', ['height_m'], [], {})
    assert 'ارتفاع' in follow_up('احسب', ['height_m'], [], {})


def test_explicit_negative_washability():
    assert explicit_facts('not washable', {'product_names': []})['washable'] is False


def test_finish_in_product_name_is_not_a_customer_preference():
    facts = explicit_facts('Compare Jotashield Matt', {'product_names': [], 'finish': 'matt'})
    assert facts['product_names'] == ['Jotashield Matt']
    assert facts['finish'] is None


def test_partial_model_json_and_comparison():
    raw = '{"intent":"compare","product_names":["Fenomastic Wonderwall","Majestic Pure Color"]}'
    assert parse_extraction(raw)['length_m'] is None
    result = respond('Compare Fenomastic Wonderwall and Majestic Pure Color', new_conversation(),
                     FakeStore(), FakeListLLM(responses=[raw, ANSWER]))
    assert result['comparison'] and not result['missing_information']


def test_unknown_product_never_substitutes_another():
    result = respond('Calculate Unknown Paint with 4 by 5 meters and 3 meters high',
                     new_conversation(), FakeStore(), FakeListLLM(responses=[EXTRACT, ANSWER]))
    assert result['recommended_products'] == []


def test_warranty_does_not_request_room_dimensions():
    result = respond('What is the warranty for Fenomastic Wonderwall?', new_conversation(),
                     FakeStore(), FakeListLLM(responses=[EXTRACT, ANSWER]))
    assert result['notice'] and result['follow_up_question'] is None


def test_arabic_numeric_facts_override_bad_model_types():
    raw = '{"intent":"calculate","coats":"وشين"}'
    facts = explicit_facts('احسب فينوماستك وندروول لأوضة ٤ في ٥ متر ارتفاع ٣ متر، مفيش فتحات، وشين، الميزانية ٣٠٠٠ جنيه', parse_extraction(raw))
    assert (facts['length_m'], facts['width_m'], facts['height_m'], facts['coats'], facts['openings_m2']) == (4, 5, 3, 2, 0)


def test_arabic_memory_keeps_product_and_calculates_after_coat_question():
    state = new_conversation()
    stale = EXTRACT.replace('"product_names":[]', '"product_names":[]')
    question = stale.replace('"intent":"recommend"', '"intent":"question"')
    model = FakeListLLM(responses=[stale, ANSWER, stale, ANSWER, question, ANSWER])
    respond('أوضة ٤ في ٥ متر وارتفاع الحوائط ٣ متر، مفيش فتحات، وشين فينوماستك وندروول، الميزانية ٣٠٠٠ جنيه', state, FakeStore(), model)
    updated = respond('زود الميزانية ٥٠٠٠ جنيه', state, FakeStore(), model)
    assert updated['requirements']['product_names'] == ['Fenomastic Wonderwall']
    result = respond('لو وش واحد', state, FakeStore(), model)
    assert result['recommended_products'][0]['estimate']['conservative_l'] == pytest.approx(54 / 7.6)
