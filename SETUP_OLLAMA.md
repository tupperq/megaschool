# Инструкция по настройке Ollama для локального тестирования

## Установка Ollama (Windows)

1. Скачайте и установите Ollama с официального сайта:
   ```
   https://ollama.com/download/windows
   ```

2. После установки Ollama запустится автоматически как служба

3. Проверьте установку:
   ```powershell
   ollama --version
   ```

## Установка модели LLaVA

Откройте PowerShell и выполните:

```powershell
# Для LLaVA 13B (рекомендуемая)
ollama pull llava:13b
```

Или для более легкой версии (если не хватает RAM):

```powershell
# LLaVA 7B (менее точная, но быстрее)
ollama pull llava:7b
```

## Проверка работы

```powershell
# Проверка установленных моделей
ollama list

# Тест модели
ollama run llava:13b
```

## Запуск приложения

После установки Ollama и модели:

```powershell
# Установите зависимости Python
pip install -r requirements.txt

# Запустите приложение
python main.py
```

Приложение будет доступно по адресу: http://localhost:8000

## Тестирование

```powershell
# Запустите тесты API
python test_api.py
```

## Системные требования

- RAM: 16 GB (минимум 8 GB для llava:7b)
- Место на диске: ~8 GB для модели
- CPU: 4+ ядра (рекомендуется)
- GPU: опционально (ускоряет обработку)
