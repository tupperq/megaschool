"""Pydantic модели для API."""

from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class DiagramType(str, Enum):
    """Типы диаграмм."""
    AUTO = "auto"
    BPMN = "bpmn"
    UML = "uml"
    FLOWCHART = "flowchart"


class OutputFormat(str, Enum):
    """Форматы вывода."""
    TEXT = "text"
    JSON = "json"
    MARKDOWN = "markdown"


class DetailLevel(str, Enum):
    """Уровни детализации."""
    BRIEF = "brief"
    DETAILED = "detailed"


class AnalyzeRequest(BaseModel):
    """Запрос на анализ диаграммы."""
    
    image: str = Field(..., description="Base64 encoded image or URL")
    options: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Processing options"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "image": "data:image/png;base64,iVBORw0KG...",
                "options": {
                    "diagram_type": "auto",
                    "output_format": "json",
                    "include_graph": True,
                    "detail_level": "detailed"
                }
            }
        }


class StepInfo(BaseModel):
    """Информация о шаге процесса."""
    
    step: Optional[int] = Field(None, description="Step number")
    description: str = Field(..., description="Step description")
    role: Optional[str] = Field(None, description="Role responsible for step")


class ProcessingMetadata(BaseModel):
    """Метаданные обработки."""
    
    processing_time: float = Field(..., description="Total processing time in seconds")
    blocks_detected: int = Field(..., description="Number of blocks detected")
    connections: int = Field(..., description="Number of connections detected")
    swim_lanes: int = Field(0, description="Number of swim lanes detected")
    roles: List[str] = Field(default_factory=list, description="Roles in the process")
    has_branches: bool = Field(False, description="Whether process has branches")


class AnalyzeResponse(BaseModel):
    """Ответ на анализ диаграммы."""
    
    status: str = Field(..., description="Processing status")
    data: Optional[Dict[str, Any]] = Field(None, description="Processing results")
    error: Optional[Dict[str, str]] = Field(None, description="Error information")
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "success",
                "data": {
                    "diagram_type": "bpmn",
                    "description": "Процесс состоит из...",
                    "structured_steps": [],
                    "metadata": {
                        "processing_time": 15.2,
                        "blocks_detected": 12,
                        "connections": 15
                    }
                }
            }
        }


class GenerateDiagramRequest(BaseModel):
    """Запрос на генерацию диаграммы."""
    
    description: str = Field(..., description="Text description of the process")
    format: str = Field("mermaid", description="Diagram format (mermaid|plantuml)")
    diagram_type: str = Field("flowchart", description="Type of diagram (bpmn|flowchart|sequence)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "description": "1. Начало процесса\n2. Проверка данных\n3. Обработка...",
                "format": "mermaid",
                "diagram_type": "flowchart"
            }
        }


class GenerateDiagramResponse(BaseModel):
    """Ответ на генерацию диаграммы."""
    
    status: str = Field(..., description="Processing status")
    data: Optional[Dict[str, Any]] = Field(None, description="Generated diagram")
    error: Optional[Dict[str, str]] = Field(None, description="Error information")
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "success",
                "data": {
                    "diagram_code": "flowchart TD\n  A[Start] --> B[Step 1]",
                    "format": "mermaid",
                    "preview_url": "/static/preview/xxx.png"
                }
            }
        }


class HealthResponse(BaseModel):
    """Ответ на проверку здоровья."""
    
    status: str = Field(..., description="Service status")
    services: Dict[str, str] = Field(..., description="Status of each service")
    version: str = Field(..., description="API version")
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "services": {
                    "ocr": "ready",
                    "llm": "ready",
                    "cv": "ready"
                },
                "version": "1.0.0"
            }
        }
