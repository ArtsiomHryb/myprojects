import os
import logging
from openai import OpenAI, APIError, RateLimitError, APIConnectionError
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)


class CloudClient:
    def __init__(self):
        api_key = os.getenv("CLOUD_API_KEY")
        if not api_key:
            raise ValueError("CLOUD_API_KEY не найден в .env файле.")

        self.provider = os.getenv("CLOUD_PROVIDER", "groq")
        self.model = os.getenv("CLOUD_MODEL", "openai/gpt-oss-120b")

        if self.provider == "groq":
            base_url = "https://api.groq.com/openai/v1"
        elif self.provider == "openrouter":
            base_url = "https://openrouter.ai/api/v1"
        else:
            base_url = "https://api.groq.com/openai/v1"

        self.client = OpenAI(api_key=api_key, base_url=base_url)
        logger.info(f"CloudClient: provider={self.provider}, model={self.model}")

    def chat(self, messages: list, max_tokens: int = 1024, temperature: float = 0.7) -> str:
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
            )
            return response.choices[0].message.content
        except RateLimitError:
            logger.error("Превышен лимит запросов к облаку (429).")
            return "[escalation] Ошибка: превышен лимит запросов к облаку. Попробуйте позже."
        except APIConnectionError:
            logger.error("Не удалось подключиться к облаку.")
            return "[escalation] Ошибка: нет соединения с облаком. Проверьте интернет."
        except APIError as e:
            logger.error(f"Ошибка API облака: {e}")
            return f"[escalation] Ошибка API: {e}"
        except Exception as e:
            logger.error(f"Неизвестная ошибка облака: {e}")
            return f"[escalation] Неизвестная ошибка: {e}"


cloud_client = None
try:
    cloud_client = CloudClient()
except ValueError as e:
    logger.warning(f"CloudClient не инициализирован: {e}. Эскалация недоступна.")
