"""Конфигурация приложения."""

import os
from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Основные настройки приложения."""
    
    # Application
    app_name: str = "Diagram Recognition System"
    app_version: str = "1.0.0"
    debug: bool = False
    log_level: str = "INFO"
    
    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 1
    
    # GPU
    use_gpu: bool = False
    gpu_device: int = 0
    
    # LLM (Qwen3-VL для распознавания русского текста)
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3-vl:latest"
    llm_temperature: float = 0.2
    llm_max_tokens: int = 512
    
    # OCR
    ocr_lang: str = "ru,en"
    ocr_use_gpu: bool = False
    
    # Processing
    max_image_size: int = 2048
    cv_detection_min_area: int = 100
    ocr_confidence_threshold: float = 0.5
    
    # Performance
    enable_cache: bool = True
    cache_backend: str = "memory"
    redis_url: Optional[str] = None
    
    # Timeouts
    request_timeout: int = 30
    llm_timeout: int = 20
    
    # Paths
    base_dir: Path = Path(__file__).resolve().parent.parent.parent
    models_dir: Path = base_dir / "models"
    data_dir: Path = base_dir / "data"
    upload_dir: Path = base_dir / "uploads"
    static_dir: Path = base_dir / "static"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Создаем необходимые директории
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.static_dir.mkdir(parents=True, exist_ok=True)


# Глобальный экземпляр настроек
settings = Settings()
