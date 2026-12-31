"""Conversation state is created per UI session and explicitly resettable."""


def new_conversation():
    return {"history": [], "requirements": {}, "recommendations": []}


def reset_conversation(state):
    state.clear()
    state.update(new_conversation())


def remember(state, role, message):
    if role not in ("user", "assistant"):
        raise ValueError("Invalid role")
    state["history"].append({"role": role, "content": message})
    state["history"] = state["history"][-12:]
