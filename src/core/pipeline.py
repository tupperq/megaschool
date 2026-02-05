"""Главный pipeline обработки диаграмм через multimodal LLM."""

from typing import Dict, Optional, Union
import base64

import numpy as np
from loguru import logger

from src.core.config import settings
from src.services.llm_service import LLMService
from src.utils.image_utils import load_image
from src.utils.metrics import PerformanceMetrics


class DiagramRecognitionPipeline:
    """
    Pipeline для распознавания и описания диаграмм через multimodal LLM.
    
    Новый подход:
    1. Загрузка изображения
    2. Прямой анализ через multimodal LLM (LLaVA)
    3. Извлечение структурированных данных
    """
    
    def __init__(self):
        """Инициализация pipeline."""
        self.metrics = PerformanceMetrics()
        self.llm = LLMService()
        logger.info("Multimodal pipeline инициализирован")
    
    def process(self, image_source: Union[str, bytes, np.ndarray],
                options: Optional[Dict] = None) -> Dict:
        """
        Обрабатывает диаграмму через multimodal LLM и возвращает описание.
        
        Args:
            image_source: Источник изображения (путь, байты, base64, numpy array)
            options: Опции обработки:
                - diagram_type: тип диаграммы (auto|bpmn|uml|flowchart)
                - output_format: формат выхода (text|json|markdown)
                - detail_level: уровень детализации (brief|detailed)
                
        Returns:
            Словарь с результатами обработки
        """
        self.metrics.reset()
        
        # Опции по умолчанию
        if options is None:
            options = {}
        
        diagram_type = options.get('diagram_type', 'auto')
        detail_level = options.get('detail_level', 'detailed')
        
        logger.info(f"Начало обработки через multimodal LLM (тип: {diagram_type})")
        
        try:
            # 1. Загрузка изображения
            with self.metrics.measure("1_image_loading"):
                image = load_image(image_source)
                self.metrics.set_metadata('image_shape', image.shape[:2])
            
            # 2. Прямой анализ через multimodal LLM
            with self.metrics.measure("2_multimodal_analysis"):
                llm_result = self.llm.analyze_diagram_image(
                    image, 
                    diagram_type=diagram_type,
                    detail_level=detail_level
                )
            
            # Формируем нумерованный список шагов
            steps = llm_result.get('steps', [])
            numbered_list = '\n'.join([f"{i+1}. {step}" for i, step in enumerate(steps)])
            
            # Формируем итоговый результат
            result = {
                'status': 'success',
                'data': {
                    'steps': steps,
                    'steps_text': numbered_list,
                    'steps_count': len(steps),
                    'metadata': {
                        'processing_time': self.metrics.get_total_time(),
                        'model': settings.ollama_model
                    }
                }
            }
            
            # Логируем результаты
            self.metrics.log_summary()
            logger.info(f"Обработка завершена успешно за {self.metrics.get_total_time():.2f}s")
            
            return result
            
        except Exception as e:
            logger.error(f"Ошибка при обработке: {e}", exc_info=True)
            
            return {
                'status': 'error',
                'error': {
                    'message': str(e),
                    'type': type(e).__name__
                },
                'data': None
            }
    
    def process_batch(self, image_sources: list,
                     options: Optional[Dict] = None) -> list:
        """
        Обрабатывает несколько диаграмм.
        
        Args:
            image_sources: Список источников изображений
            options: Общие опции обработки
            
        Returns:
            Список результатов для каждой диаграммы
        """
        logger.info(f"Начало пакетной обработки {len(image_sources)} диаграмм")
        
        results = []
        
        for idx, image_source in enumerate(image_sources):
            logger.info(f"Обработка диаграммы {idx + 1}/{len(image_sources)}")
            
            result = self.process(image_source, options)
            results.append(result)
        
        logger.info(f"Пакетная обработка завершена")
        
        return results
    
    def get_intermediate_results(self, image_source: Union[str, bytes, np.ndarray]) -> Dict:
        """
        Возвращает промежуточные результаты для отладки.
        
        Args:
            image_source: Источник изображения
            
        Returns:
            Словарь с результатами
        """
        logger.info("Получение промежуточных результатов через multimodal LLM")
        
        try:
            image = load_image(image_source)
            
            # Запрашиваем у LLM детальный анализ
            result = self.llm.analyze_diagram_image(
                image, 
                diagram_type='auto',
                detail_level='detailed'
            )
            
            return {
                'status': 'success',
                'stages': {
                    'image_shape': image.shape[:2],
                    'analysis': result
                }
            }
            
        except Exception as e:
            logger.error(f"Ошибка при получении промежуточных результатов: {e}")
            return {
                'status': 'error',
                'error': str(e)
            }


# Глобальный экземпляр pipeline
_pipeline_instance = None


def get_pipeline() -> DiagramRecognitionPipeline:
    """
    Возвращает синглтон экземпляр pipeline.
    
    Returns:
        Экземпляр DiagramRecognitionPipeline
    """
    global _pipeline_instance
    
    if _pipeline_instance is None:
        _pipeline_instance = DiagramRecognitionPipeline()
    
    return _pipeline_instance


def process_diagram(image_source: Union[str, bytes, np.ndarray],
                   options: Optional[Dict] = None) -> Dict:
    """
    Удобная функция для обработки одной диаграммы.
    
    Args:
        image_source: Источник изображения
        options: Опции обработки
        
    Returns:
        Результаты обработки
    """
    pipeline = get_pipeline()
    return pipeline.process(image_source, options)
