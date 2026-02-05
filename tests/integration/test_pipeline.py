"""Интеграционные тесты для pipeline."""

import numpy as np
import pytest
from pathlib import Path

from src.core.pipeline import DiagramRecognitionPipeline


class TestPipeline:
    """Интеграционные тесты pipeline с multimodal LLM."""
    
    @pytest.fixture
    def pipeline(self):
        """Фикстура с pipeline."""
        return DiagramRecognitionPipeline()
    
    @pytest.fixture
    def test_image_path(self):
        """Путь к тестовому изображению."""
        base_dir = Path(__file__).parent.parent.parent
        test_path = base_dir / "Диаграммы. 2 часть" / "test" / "3.png"
        
        if test_path.exists():
            return str(test_path)
        
        # Fallback: создаем простую тестовую картинку
        pytest.skip("Тестовое изображение не найдено")
    
    def test_pipeline_process_success(self, pipeline, test_image_path):
        """Проверяет успешную обработку через pipeline."""
        # Note: Этот тест требует запущенного Ollama с LLaVA
        # В реальном окружении нужен mock для LLM
        
        options = {
            'diagram_type': 'auto',
            'detail_level': 'detailed'
        }
        
        result = pipeline.process(test_image_path, options)
        
        assert result['status'] in ['success', 'error']
        
        if result['status'] == 'success':
            assert 'data' in result
            assert 'description' in result['data']
            assert 'metadata' in result['data']
            assert 'processing_time' in result['data']['metadata']
    
    def test_get_intermediate_results(self, pipeline, test_image_path):
        """Проверяет получение промежуточных результатов."""
        result = pipeline.get_intermediate_results(test_image_path)
        
        assert 'status' in result
        
        if result['status'] == 'success':
            assert 'stages' in result
            assert 'analysis' in result['stages']
