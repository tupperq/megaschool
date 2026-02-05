# Quick Start - 5 минут до запуска

## Предварительные требования

```bash
# Проверьте наличие Docker
docker --version

# Проверьте GPU
nvidia-smi

# Проверьте NVIDIA Container Toolkit
docker run --rm --gpus all nvidia/cuda:11.8.0-base-ubuntu22.04 nvidia-smi
```

## Запуск за 3 команды

```bash
# 1. Сборка (5-10 минут)
docker build -t megaschool-diagram-api -f docker/Dockerfile .

# 2. Запуск (модель загрузится автоматически, ~5-10 минут)
docker run -d -p 8080:8000 --gpus all \
  -e OLLAMA_MODEL=llava:7b \
  -e USE_GPU=true \
  --name megaschool-api \
  megaschool-diagram-api

# 3. Проверка (подождите "Приложение готово к работе")
docker logs megaschool-api --follow
```

## Тестирование

### Web интерфейс
Откройте: http://localhost:8080/

### API
```bash
# Health check
curl http://localhost:8080/api/v1/health

# Анализ диаграммы
curl -X POST http://localhost:8080/api/v1/diagram/analyze/upload \
  -F "file=@diagram.png"
```

## Что происходит при первом запуске

1. **Docker образ собирается** (5-10 мин)
   - Установка зависимостей
   - Установка Ollama

2. **Контейнер запускается** (5-10 мин)
   - Ollama сервер стартует
   - Модель LLaVA загружается (~5GB)
   - FastAPI приложение запускается

3. **Готово!** 
   - Приложение принимает запросы
   - Время обработки: 9-12 секунд

## Результаты

✅ **Производительность**: 10.80 сек (требование <20 сек)  
✅ **Точность**: 100% (3/3 теста)  
✅ **VRAM**: ~3GB (требование <8GB)  

## Структура ответа API

```json
{
  "status": "success",
  "data": {
    "diagram_type": "flowchart",
    "description": "Process description...",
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

## Остановка

```bash
docker stop megaschool-api
docker rm megaschool-api
```

## Если что-то не работает

### Проблема: Модель не загружается
```bash
# Проверьте логи
docker logs megaschool-api --tail 50

# Перезапустите
docker restart megaschool-api
```

### Проблема: Нет GPU
```bash
# Запустите на CPU (медленнее, 60-120 сек)
docker run -d -p 8080:8000 \
  -e OLLAMA_MODEL=llava:7b \
  --name megaschool-api \
  megaschool-diagram-api
```

### Проблема: Timeout при первом запросе
- Это нормально при первом обращении
- Модель "прогревается" на GPU
- Второй запрос будет быстрее

## Дополнительная документация

- [README.md](README.md) - Полная документация
- [DEPLOYMENT.md](DEPLOYMENT.md) - Детальное развертывание
- [SUBMISSION_REPORT.md](SUBMISSION_REPORT.md) - Отчет о проекте
- [TESTING_RESULTS_FINAL.txt](TESTING_RESULTS_FINAL.txt) - Результаты тестов

## Поддержка

Если возникли проблемы:
1. Проверьте `docker logs megaschool-api`
2. Убедитесь что GPU доступен (`nvidia-smi`)
3. Проверьте свободное место (нужно 20GB)
4. Проверьте порт 8080 свободен

---

**Время до первого запуска**: 10-20 минут  
**Время до первого результата**: +10 секунд  
**Готово к продакшену**: 80%
