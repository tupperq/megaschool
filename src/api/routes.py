"""REST API endpoints."""

import base64
from io import BytesIO

from fastapi import APIRouter, HTTPException, UploadFile, File
from fastapi.responses import JSONResponse
from loguru import logger

from src.api.models import (
    AnalyzeRequest,
    AnalyzeResponse,
    GenerateDiagramRequest,
    GenerateDiagramResponse,
    HealthResponse,
)
from src.core.config import settings
from src.core.pipeline import process_diagram
from src.services.diagram_generator import generate_diagram_from_text

router = APIRouter()


@router.post("/diagram/analyze", response_model=AnalyzeResponse)
async def analyze_diagram(request: AnalyzeRequest):
    """
    Анализирует диаграмму и возвращает текстовое описание.
    
    - **image**: Base64 encoded image
    - **options**: Processing options (diagram_type, output_format, etc.)
    
    Returns:
    - **description**: Text description of the diagram
    - **structured_steps**: List of structured steps
    - **metadata**: Processing metadata
    - **graph** (optional): Graph structure
    """
    try:
        logger.info("POST /api/v1/diagram/analyze")
        
        # Обрабатываем изображение
        result = process_diagram(
            request.image,
            request.options or {}
        )
        
        return AnalyzeResponse(**result)
        
    except Exception as e:
        logger.error(f"Ошибка при анализе: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/diagram/analyze/upload")
async def analyze_diagram_upload(file: UploadFile = File(...)):
    """
    Анализирует загруженную диаграмму.
    
    - **file**: Image file (png, jpg, jpeg)
    
    Returns:
    - Same as /diagram/analyze
    """
    try:
        logger.info(f"POST /api/v1/diagram/analyze/upload: {file.filename}")
        
        # Читаем файл
        contents = await file.read()
        
        # Обрабатываем
        result = process_diagram(contents)
        
        return JSONResponse(content=result)
        
    except Exception as e:
        logger.error(f"Ошибка при загрузке: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/diagram/generate", response_model=GenerateDiagramResponse)
async def generate_diagram(request: GenerateDiagramRequest):
    """
    Генерирует диаграмму из текстового описания (обратная задача).
    
    - **description**: Text description of the process
    - **format**: Diagram format (mermaid, plantuml)
    - **diagram_type**: Type of diagram (bpmn, flowchart, sequence)
    
    Returns:
    - **diagram_code**: Generated diagram code
    - **format**: Format of the diagram
    - **preview_url** (optional): URL to preview image
    """
    try:
        logger.info("POST /api/v1/diagram/generate")
        
        # Генерируем диаграмму
        result = generate_diagram_from_text(
            request.description,
            request.format,
            request.diagram_type
        )
        
        return GenerateDiagramResponse(**result)
        
    except Exception as e:
        logger.error(f"Ошибка при генерации: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Проверяет состояние сервиса и всех компонентов.
    
    Returns:
    - **status**: Overall service status
    - **services**: Status of each component (ocr, llm, cv)
    - **version**: API version
    """
    try:
        logger.debug("GET /api/v1/health")
        
        # Проверяем доступность компонентов
        services_status = {
            'ocr': 'ready',  # PaddleOCR всегда готов
            'cv': 'ready',   # OpenCV всегда готов
            'llm': 'unknown'  # Проверим Ollama
        }
        
        # Проверка Ollama
        try:
            import requests
            response = requests.get(
                f"{settings.ollama_base_url}/api/tags",
                timeout=2
            )
            if response.status_code == 200:
                services_status['llm'] = 'ready'
            else:
                services_status['llm'] = 'unavailable'
        except:
            services_status['llm'] = 'unavailable'
        
        # Общий статус
        overall_status = 'healthy' if all(
            s in ['ready', 'unknown'] for s in services_status.values()
        ) else 'degraded'
        
        return HealthResponse(
            status=overall_status,
            services=services_status,
            version=settings.app_version
        )
        
    except Exception as e:
        logger.error(f"Ошибка при health check: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "description": "Diagram Recognition and Description System",
        "docs_url": "/docs",
        "health_url": "/api/v1/health"
    }
