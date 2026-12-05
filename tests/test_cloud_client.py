from unittest.mock import MagicMock
import pytest
from core.models.cloud_client import CloudClient, CloudProvider, ProviderError
from core.models.routing import classify_tier


@pytest.fixture
def client():
    c = CloudClient.__new__(CloudClient)
    c.tier1_primary = MagicMock(spec=CloudProvider)
    c.tier1_fallback = MagicMock(spec=CloudProvider)
    c.tier2 = MagicMock(spec=CloudProvider)
    return c


def test_tier1_primary_succeeds(client):
    client.tier1_primary.chat.return_value = "groq_ok"
    assert client.chat([], tier=1) == "groq_ok"
    client.tier1_fallback.chat.assert_not_called()


def test_tier1_fallback_on_primary_error(client):
    client.tier1_primary.chat.side_effect = ProviderError("403")
    client.tier1_fallback.chat.return_value = "deepseek_ok"
    assert client.chat([], tier=1) == "deepseek_ok"


def test_tier1_all_fail(client):
    client.tier1_primary.chat.side_effect = ProviderError("403")
    client.tier1_fallback.chat.side_effect = ProviderError("429")
    result = client.chat([], tier=1)
    assert "Все провайдеры недоступны" in result


def test_tier2_succeeds(client):
    client.tier2.chat.return_value = "reasoned"
    assert client.chat([], tier=2) == "reasoned"
    client.tier1_primary.chat.assert_not_called()


def test_tier2_falls_back_to_tier1(client):
    client.tier2.chat.side_effect = ProviderError("timeout")
    client.tier1_primary.chat.return_value = "tier1_saved"
    assert client.chat([], tier=2) == "tier1_saved"


def test_tier2_missing_falls_back(client):
    client.tier2 = None
    client.tier1_primary.chat.return_value = "tier1"
    assert client.chat([], tier=2) == "tier1"


def test_classify_tier_simple():
    assert classify_tier("Какая инфляция в Беларуси?") == 1
    assert classify_tier("Привет") == 1


def test_classify_tier_analysis_keywords():
    assert classify_tier("Проанализируй мои расходы") == 2
    assert classify_tier("Сравни Python и Go для бэкенда") == 2
    assert classify_tier("Объясни почему это работает") == 2
    assert classify_tier("Спланируй архитектуру проекта") == 2


def test_classify_tier_long_text():
    assert classify_tier("a" * 350) == 2
