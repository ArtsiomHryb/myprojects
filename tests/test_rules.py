from core.graph.rules import rule_based_intent


def test_chat_returns_none():
    assert rule_based_intent("Привет, как дела?") is None
    assert rule_based_intent("Hello, how are you?") is None


def test_code_detected():
    assert rule_based_intent("Напиши функцию на Python для сортировки") == "code"
    assert rule_based_intent("реализуй класс для парсинга") == "code"
    assert rule_based_intent("def hello(): return 1") == "code"


def test_research_detected():
    assert rule_based_intent("Найди свежие данные по инфляции в Беларуси") == "research"
    assert rule_based_intent("Какая инфляция в 2025 году?") == "research"
    assert rule_based_intent("поищи последние новости") == "research"


def test_code_has_priority_over_research():
    assert rule_based_intent("Напиши парсер новостей на Python") == "code"


def test_determinism():
    text = "Напиши функцию сортировки"
    results = {rule_based_intent(text) for _ in range(100)}
    assert results == {"code"}, "rule_based_intent должен быть детерминирован"
