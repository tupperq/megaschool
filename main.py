"""Главный файл приложения FastAPI."""

import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from loguru import logger

# Добавляем src в path для импортов
sys.path.insert(0, str(Path(__file__).parent))

from src.api.routes import router
from src.core.config import settings

# Настройка логирования
logger.remove()  # Удаляем стандартный хендлер
logger.add(
    sys.stderr,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
    level=settings.log_level,
    colorize=True
)

# Создание приложения
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Система распознавания и описания BPMN, UML и блок-схем",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # В продакшене нужно ограничить
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Подключаем статику
if settings.static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(settings.static_dir)), name="static")

# Подключаем роутер
app.include_router(router, prefix="/api/v1", tags=["diagrams"])

# Корневой путь - отдаём index.html
from fastapi.responses import FileResponse

@app.get("/")
async def root():
    """Корневая страница - Web UI."""
    index_path = settings.static_dir / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return {"message": "Web UI not available. Use /docs for API documentation."}


@app.on_event("startup")
async def startup_event():
    """Инициализация при запуске."""
    logger.info(f"Запуск {settings.app_name} v{settings.app_version}")
    logger.info(f"Debug mode: {settings.debug}")
    logger.info(f"Use GPU: {settings.use_gpu}")
    logger.info(f"Ollama: {settings.ollama_base_url}")
    logger.info(f"Model: {settings.ollama_model}")
    
    # Создаём необходимые директории
    settings.models_dir.mkdir(parents=True, exist_ok=True)
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    
    logger.info("Приложение готово к работе")


@app.on_event("shutdown")
async def shutdown_event():
    """Очистка при остановке."""
    logger.info("Остановка приложения")


if __name__ == "__main__":
    import uvicorn
    
    logger.info(f"Запуск сервера на {settings.host}:{settings.port}")
    
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        workers=settings.workers,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )
