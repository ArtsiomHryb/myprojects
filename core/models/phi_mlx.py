import mlx.core as mx
from mlx_lm import load, generate
from mlx_lm.sample_utils import make_sampler
import json
import ast
import logging

logger = logging.getLogger(__name__)


def _parse_json_lenient(text: str) -> dict:
    """
    Извлекает JSON-словарь из ответа модели.
    Три стратегии: строгий JSON → Python dict (одинарные кавычки) → замена кавычек.
    """
    start = text.find("{")
    end = text.rfind("}") + 1
    if start == -1 or end == 0:
        raise ValueError(f"Нет JSON-объекта в ответе: {text[:200]!r}")
    candidate = text[start:end]

    # Стратегия 1: стандартный JSON
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        pass

    # Стратегия 2: Python dict (одинарные кавычки) — безопасный literal_eval
    try:
        result = ast.literal_eval(candidate)
        if isinstance(result, dict):
            logger.warning(f"JSON-fallback: использован ast.literal_eval → {result}")
            return result
    except (ValueError, SyntaxError):
        pass

    # Стратегия 3: грубая замена кавычек (сработает, если внутри нет апострофов)
    try:
        return json.loads(candidate.replace("'", '"'))
    except json.JSONDecodeError as e:
        raise ValueError(f"Все стратегии парсинга провалились: {e}. Ответ: {candidate[:200]!r}")


class PhiMLX:
    def __init__(self, model_path: str = "mlx-community/Qwen2.5-Coder-3B-Instruct-4bit"):
        limit_bytes = int(1.8 * 1024**3)
        mx.set_cache_limit(limit_bytes)
        logger.info(f"Установлен лимит кэша MLX: {limit_bytes / 1024**3:.2f} GB")
        logger.info(f"Загрузка модели: {model_path}...")
        self.model, self.tokenizer = load(model_path)
        logger.info("Модель успешно загружена.")

    def generate_guided_json(self, prompt: str, schema: dict) -> dict:
        """Генерация строгого JSON для supervisor. temp=0, lenient-парсинг."""
        system_prompt = (
            "You are a strict JSON generator. Output ONLY a single JSON object. "
            "Use DOUBLE QUOTES for keys and string values. No markdown, no comments, "
            "no trailing commas, no extra text. "
            f"Schema: {json.dumps(schema)}."
        )
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ]
        prompt_formatted = self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        sampler = make_sampler(temp=0.0)
        response = generate(
            self.model, self.tokenizer,
            prompt=prompt_formatted,
            max_tokens=64,
            sampler=sampler,
        )

        try:
            return _parse_json_lenient(response)
        except ValueError as e:
            logger.error(f"Не удалось распарсить ответ: {e}")
            return {"intent": "chat"}

    def chat(self, messages: list, max_tokens: int = 1024, temp: float = 0.7) -> str:
        """Диалоговая генерация с полным списком сообщений (system + history)."""
        prompt = self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        sampler = make_sampler(temp=temp)
        return generate(
            self.model, self.tokenizer,
            prompt=prompt,
            max_tokens=max_tokens,
            sampler=sampler,
        )

    def generate_text(self, prompt: str, max_tokens: int = 2048) -> str:
        """Однокодовый текстовый режим (для тестов/утилит)."""
        sampler = make_sampler(temp=0.7)
        return generate(
            self.model, self.tokenizer,
            prompt=prompt,
            max_tokens=max_tokens,
            sampler=sampler,
        )

    def count_tokens(self, text: str) -> int:
        return len(self.tokenizer.encode(text))

    def clear_cache_if_needed(self, pressure_level: float):
        if pressure_level > 0.8:
            logger.warning("Высокое давление на память. Очистка кэша MLX.")
            mx.clear_cache()
