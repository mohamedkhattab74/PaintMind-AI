from src.memory import new_conversation, remember, reset_conversation


def test_session_isolation_and_reset():
    first, second = new_conversation(), new_conversation()
    first["requirements"]["budget_egp"] = 3000
    remember(first, "user", "hello")
    assert second == {"history": [], "requirements": {}, "recommendations": []}
    reset_conversation(first)
    assert first == second
