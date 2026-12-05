import os
import logging
from openai import (
    OpenAI, APIError, RateLimitError, APIConnectionError,
    AuthenticationError, PermissionDeniedError,
)
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)


class ProviderError(Exception):
    pass


class CloudProvider:
    def __init__(self, name: str, api_key: str, base_url: str, model: str):
        self.name = name
        self.model = model
        self.client = OpenAI(api_key=api_key, base_url=base_url)

    def chat(self, messages: list, max_tokens: int = 1024, temperature: float = 0.7) -> str:
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
            )
            return response.choices[0].message.content
        except (AuthenticationError, PermissionDeniedError) as e:
            raise ProviderError(f"{self.name}: auth/forbidden") from e
        except RateLimitError as e:
            raise ProviderError(f"{self.name}: rate limit") from e
        except APIConnectionError as e:
            raise ProviderError(f"{self.name}: connection error") from e
        except APIError as e:
            raise ProviderError(f"{self.name}: api error: {e}") from e


class CloudClient:
    def __init__(self):
        groq_key = os.getenv("CLOUD_API_KEY")
        ds_key = os.getenv("DEEPSEEK_API_KEY")

        self.tier1_primary = None
        self.tier1_fallback = None
        self.tier2 = None

        if groq_key:
            self.tier1_primary = CloudProvider(
                "groq",
                groq_key,
                "https://api.groq.com/openai/v1",
                os.getenv("CLOUD_MODEL", "openai/gpt-oss-120b"),
            )

        if ds_key:
            self.tier1_fallback = CloudProvider(
                "deepseek-tier1",
                ds_key,
                "https://api.deepseek.com",
                os.getenv("TIER1_FALLBACK_MODEL", "deepseek-chat"),
            )
            self.tier2 = CloudProvider(
                "deepseek-tier2",
                ds_key,
                "https://api.deepseek.com",
                os.getenv("TIER2_MODEL", "deepseek-reasoner"),
            )

        if not self.tier1_primary and not self.tier1_fallback:
            raise ValueError(
                "Нужен хотя бы один ключ: CLOUD_API_KEY (Groq) или DEEPSEEK_API_KEY"
            )

        active = [p.name for p in (self.tier1_primary, self.tier1_fallback, self.tier2) if p]
        logger.info(f"CloudClient активен. Провайдеры: {active}")

    def chat(self, messages: list, tier: int = 1,
             max_tokens: int = 1024, temperature: float = 0.7) -> str:
        if tier == 2:
            if not self.tier2:
                logger.warning("Tier 2 не настроен → откат на Tier 1")
                return self.chat(messages, tier=1, max_tokens=max_tokens, temperature=temperature)
            try:
                return self.tier2.chat(messages, max_tokens, temperature)
            except ProviderError as e:
                logger.warning(f"Tier 2 упал ({e}) → откат на Tier 1")
                return self.chat(messages, tier=1, max_tokens=max_tokens, temperature=temperature)

        errors = []
        if self.tier1_primary:
            try:
                return self.tier1_primary.chat(messages, max_tokens, temperature)
            except ProviderError as e:
                errors.append(str(e))
                logger.warning(f"Tier1 primary упал ({e}) → пробуем fallback")

        if self.tier1_fallback:
            try:
                return self.tier1_fallback.chat(messages, max_tokens, temperature)
            except ProviderError as e:
                errors.append(str(e))
                logger.error(f"Tier1 fallback упал ({e})")

        return f"[escalation] Все провайдеры недоступны: {'; '.join(errors)}"


cloud_client = None
try:
    cloud_client = CloudClient()
except ValueError as e:
    logger.warning(f"CloudClient не инициализирован: {e}")
