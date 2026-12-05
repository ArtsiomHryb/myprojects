from core.graph.hashing import compute_state_hash


def test_hash_is_deterministic():
    state = {
        "intent": "chat",
        "conscious_state": {"user_intent": "x", "current_task": "", "constraints": []},
    }
    h1 = compute_state_hash(state)
    h2 = compute_state_hash(state)
    assert h1 == h2
    assert len(h1) == 64


def test_hash_changes_with_intent():
    s1 = {"intent": "chat", "conscious_state": {}}
    s2 = {"intent": "code", "conscious_state": {}}
    assert compute_state_hash(s1) != compute_state_hash(s2)


def test_hash_changes_with_conscious_state():
    s1 = {"intent": "chat", "conscious_state": {"x": 1}}
    s2 = {"intent": "chat", "conscious_state": {"x": 2}}
    assert compute_state_hash(s1) != compute_state_hash(s2)
