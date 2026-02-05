# Руководство по развертыванию

## Требования

- Docker с поддержкой GPU (NVIDIA Container Toolkit)
- NVIDIA GPU с минимум 8GB VRAM (протестировано на RTX 4060)
- 20GB свободного места на диске

## Быстрый старт

### 1. Сборка Docker образа

```bash
docker build -t megaschool-diagram-api -f docker/Dockerfile .
```

### 2. Запуск на GPU

```bash
docker run -d \
  -p 8080:8000 \
  --gpus all \
  -e OLLAMA_MODEL=llava:7b \
  -e USE_GPU=true \
  --name megaschool-api \
  megaschool-diagram-api
```

### 3. Ожидание загрузки модели

При первом запуске модель LLaVA будет загружена автоматически (~5GB).
Это займет 5-10 минут в зависимости от скорости интернета.

Проверить готовность:
```bash
docker logs megaschool-api --tail 20
```

Дождитесь сообщения: `Приложение готово к работе`

### 4. Тестирование

```bash
curl http://localhost:8080/api/v1/health
```

## Использование API

### Анализ диаграммы

```bash
curl -X POST http://localhost:8080/api/v1/diagram/analyze/upload \
  -F "file=@diagram.png"
```

### Ответ

```json
{
  "status": "success",
  "data": {
    "diagram_type": "flowchart",
    "description": "Детальное описание процесса...",
    "structured_steps": [
      {"step": 1, "name": "Start", "description": "..."},
      {"step": 2, "name": "Process", "description": "..."}
    ],
    "metadata": {
      "processing_time": 10.5,
      "model": "llava:7b"
    }
  }
}
```

## Web интерфейс

Откройте в браузере: http://localhost:8080/

## Производительность

- **Среднее время обработки**: 9-12 секунд
- **Требование**: <20 секунд ✓
- **Использование VRAM**: ~3GB
- **Требование**: <8GB ✓

## Остановка

```bash
docker stop megaschool-api
docker rm megaschool-api
```

## Использование CPU (без GPU)

Для запуска без GPU (медленнее, 60-120 секунд):

```bash
docker run -d \
  -p 8080:8000 \
  -e OLLAMA_MODEL=llava:7b \
  --name megaschool-api \
  megaschool-diagram-api
```

## Смена модели

Поддерживаемые модели:
- `llava:7b` (рекомендуется, быстро)
- `llava:13b` (лучше качество, медленнее)
- `qwen3-vl:2b` (экспериментально)

```bash
docker run -d \
  -p 8080:8000 \
  --gpus all \
  -e OLLAMA_MODEL=llava:13b \
  --name megaschool-api \
  megaschool-diagram-api
```
