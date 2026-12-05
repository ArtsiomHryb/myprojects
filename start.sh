#!/bin/bash
# start.sh

echo "🧹 Очистка зомби-процессов SuperLocalMemory..."
# Если slm установлен глобально, он выполнит очистку. Если нет — скрипт продолжит работу.
slm reap --all || echo "⚠️ slm не найден или нет зомби-процессов. Пропускаем."

echo "🧠 Запуск AI Companion..."
# Убедимся, что виртуальное окружение активировано
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Запуск основного скрипта
python -m core.main