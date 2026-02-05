# Dockerfile для CPU-режима
FROM python:3.11-slim

LABEL maintainer="SwiGLUdiki Team"
LABEL description="Diagram Recognition System - CPU version"

# Устанавливаем системные зависимости
RUN apt-get update && apt-get install -y \
    curl \
    zstd \
    && rm -rf /var/lib/apt/lists/*

# Рабочая директория
WORKDIR /app

# Копируем requirements
COPY requirements.txt .

# Устанавливаем Python зависимости
RUN pip install --no-cache-dir -r requirements.txt

# Копируем код приложения
COPY src/ ./src/
COPY main.py .
COPY .env.example .env
COPY static/ ./static/

# Создаём необходимые директории
RUN mkdir -p models data uploads logs

# Устанавливаем Ollama (опционально - можно использовать отдельный контейнер)
RUN curl -fsSL https://ollama.com/install.sh | sh

# Переменные окружения
ENV PYTHONUNBUFFERED=1
ENV USE_GPU=false
ENV HOST=0.0.0.0
ENV PORT=8000

# Открываем порты
EXPOSE 8000
EXPOSE 11434

# Создаём entrypoint скрипт
RUN echo '#!/bin/bash\n\
set -e\n\
\n\
# Запускаем Ollama в фоне\n\
ollama serve &\n\
OLLAMA_PID=$!\n\
\n\
# Ждём запуска Ollama\n\
echo "Waiting for Ollama to start..."\n\
sleep 5\n\
\n\
# Загружаем модель если её нет\n\
if ! ollama list | grep -q "${OLLAMA_MODEL:-qwen3-vl}"; then\n\
  echo "Downloading model ${OLLAMA_MODEL:-qwen3-vl}..."\n\
  ollama pull ${OLLAMA_MODEL:-qwen3-vl}\n\
fi\n\
\n\
# Запускаем приложение\n\
exec python main.py\n\
' > /app/entrypoint.sh && chmod +x /app/entrypoint.sh

ENTRYPOINT ["/app/entrypoint.sh"]
