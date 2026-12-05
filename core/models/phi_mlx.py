import mlx.core as mx
from mlx_lm import load, generate
import json
import logging

logger = logging.getLogger(__name__)

class PhiMLX:
    def __init__(self, model_path: str = "mlx-community/Phi-4-mini-instruct-4bit"):
        # 1. Жестко ограничиваем кэш MLX (1.5 - 2 ГБ)
        limit_bytes = int(1.8 * 1024 * 1024 * 1024) # 1.8 ГБ
        mx.set_cache_limit(limit_bytes)
        logger.info(f"Установлен лимит кэша MLX: {limit_bytes / 1024**3:.2f} GB")
        
        # 2. Загружаем модель и токенизатор
        logger.info(f"Загрузка модели: {model_path}...")
        self.model, self.tokenizer = load(model_path)
        logger.info("Модель успешно загружена.")

    def generate_guided_json(self, prompt: str, schema: dict) -> dict:
        """
        Генерация строгого JSON для supervisor.
        Использует жадную генерацию (temp=0) для максимального детерминизма.
        """
        # Формируем системный промпт для строгого JSON
        system_prompt = f"You are a strict JSON generator. Output ONLY valid JSON matching this schema: {json.dumps(schema)}. Do not include markdown or extra text."
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ]
        
        # Применяем шаблон чата
        prompt_formatted = self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )

        # Генерация (ограничиваем max_tokens для классификации, чтобы не жечь память)
        response = generate(
            self.model,
            self.tokenizer,
            prompt=prompt_formatted,
            max_tokens=64, 
            temp=0.0, # Детерминизм
            verbose=False
        )

        # Парсинг (в реальности здесь нужен надежный парсер, но для MVP сойдет)
        try:
            # Ищем первую { и последнюю }
            start = response.find('{')
            end = response.rfind('}') + 1
            if start != -1 and end != 0:
                json_str = response[start:end]
                return json.loads(json_str)
        except Exception as e:
            logger.error(f"Ошибка парсинга JSON: {e}. Ответ модели: {response}")
            
        return {"intent": "chat"} # Fallback

    def generate_text(self, prompt: str, max_tokens: int = 2048) -> str:
        """Обычная генерация текста для local_phi"""
        return generate(
            self.model,
            self.tokenizer,
            prompt=prompt,
            max_tokens=max_tokens,
            temp=0.7 # Немного креативности для общения
        )

    def clear_cache_if_needed(self, pressure_level: float):
        """
        Очистка кэша ТОЛЬКО при высоком давлении (как указано в спецификации).
        pressure_level: 0.0 - 1.0
        """
        if pressure_level > 0.8:
            logger.warning("Высокое давление на память. Очистка кэша MLX.")
            mx.clear_cache()