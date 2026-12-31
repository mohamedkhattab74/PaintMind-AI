"""Exercise Streamlit without starting an Ollama server."""
from streamlit.testing.v1 import AppTest
from pathlib import Path

APP = str(Path(__file__).resolve().parents[1] / 'app.py')


def test_offline_calculator_catalog_and_reset():
    app = AppTest.from_file(APP, default_timeout=30).run()
    assert not app.exception
    next(button for button in app.button if button.label == 'Calculate').click().run()
    assert not app.exception
    assert any('54.0' in str(metric.value) for metric in app.metric)
    assert any('4250' in str(value.value) for value in app.markdown)
    next(field for field in app.text_input if field.label == 'Search products').set_value('Wonderwall').run()
    assert any('Fenomastic Wonderwall' in str(value.value) for value in app.markdown)
    assert not any('Jotashield Matt' in str(value.value) for value in app.markdown)
    next(button for button in app.button if button.label == 'Reset conversation').click().run()
    assert app.session_state['conversation']['requirements'] == {}


def test_invalid_openings_show_error():
    app = AppTest.from_file(APP, default_timeout=30).run()
    next(field for field in app.number_input if field.label == 'Doors/windows area (m²)').set_value(55).run()
    next(button for button in app.button if button.label == 'Calculate').click().run()
    assert any('openings must be smaller' in error.value for error in app.error)
