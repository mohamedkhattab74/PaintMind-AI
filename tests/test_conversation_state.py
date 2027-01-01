import json
import pytest
from langchain_core.language_models.fake import FakeListLLM
from test_chains_mocked import FakeStore
from evaluate_conversations import run_case
from stability_scenarios import development_cases
from src.conversation import explicit_updates, number_text
from src.chains import respond
from src.memory import new_conversation, reset_conversation


@pytest.mark.parametrize('name,turns', development_cases(), ids=lambda x: x if isinstance(x, str) else None)
def test_development_conversations(name, turns):
    model = FakeListLLM(responses=[json.dumps({'intent': 'question', 'height_m': 2.5, 'budget_egp': 9999})])
    result = run_case(name, turns, FakeStore(), model)
    assert all(t['passed'] for t in result['turns']), [(i, t['failures'], t['actual_state'])
                                                       for i, t in enumerate(result['turns']) if not t['passed']]


def test_written_numbers_and_replacement():
    assert number_text('five thousand') == '5000'
    assert explicit_updates('Change height from 3 to 2.8 metres')['height_m'] == 2.8
    assert explicit_updates('غير الارتفاع من ٣ إلى ٢.٥ متر')['height_m'] == 2.5
    assert explicit_updates('وش واحد بدل وشين')['coats'] == 1


@pytest.mark.parametrize('prompt,field,value', [
    ('غير الارتفاع لتلاتة متر', 'height_m', 3),
    ('زود الميزانية لخمسة آلاف جنيه', 'budget_egp', 5000),
    ('Set the height to three metres', 'height_m', 3),
    ('Change the budget to two thousand five hundred', 'budget_egp', 2500),
])
def test_written_values(prompt, field, value):
    assert explicit_updates(prompt)[field] == value


def test_ambiguous_change_does_not_mutate_state():
    state = new_conversation()
    state['requirements'] = {'height_m': 3}
    model = FakeListLLM(responses=['{"intent":"question"}'])
    result = respond('Change the height', state, FakeStore(), model)
    assert result['read_only'] and 'new value' in result['message']
    assert state['requirements'] == {'height_m': 3}
    reset_conversation(state)
    assert not state['requirements'] and not state['history']


def test_comparison_does_not_replace_customer_selection():
    state = new_conversation()
    state['requirements'] = {'product_names': ['Fenomastic Wonderwall'], 'height_m': 3}
    model = FakeListLLM(responses=['{"intent":"compare"}'])
    result = respond('Compare Fenomastic Wonderwall and Majestic Pure Color', state, FakeStore(), model)
    assert result['read_only'] and result['comparison']
    assert state['requirements'] == {'product_names': ['Fenomastic Wonderwall'], 'height_m': 3}


def test_room_edit_does_not_change_confirmed_exterior_use():
    updates = explicit_updates('Change the room to 7 by 3, keep the height', {'use': 'exterior'})
    assert updates == {'length_m': 7, 'width_m': 3}


@pytest.mark.parametrize('question,value', [('How many coats are we using?', '1'),
                                           ('What is the height?', '3'), ('قولي عدد الطبقات', '1')])
def test_direct_state_questions(question, value):
    state = new_conversation()
    state['requirements'] = {'height_m': 3, 'coats': 1}
    result = respond(question, state, FakeStore(), FakeListLLM(responses=['{"intent":"question"}']))
    assert result['read_only'] and value in result['message']
    assert state['requirements'] == {'height_m': 3, 'coats': 1}


def test_explanation_is_grounded_and_read_only():
    state = new_conversation()
    state['requirements'] = {'product_names': ['Fenomastic Wonderwall'], 'use': 'interior'}
    result = respond('Why recommend this paint?', state, FakeStore(),
                     FakeListLLM(responses=['{"intent":"recommend"}']))
    assert result['read_only'] and 'interior' in result['message']
    assert not result['recommended_products']
    assert state['requirements'] == {'product_names': ['Fenomastic Wonderwall'], 'use': 'interior'}


def test_explanation_without_a_selection_asks_for_context():
    state = new_conversation()
    result = respond('Why recommend this paint?', state, FakeStore(),
                     FakeListLLM(responses=['{"intent":"question"}']))
    assert result['read_only'] and 'name the product' in result['message']
    assert not state['requirements']
