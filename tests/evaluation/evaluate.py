"""Скрипт оценки качества системы на тестовом датасете."""

import json
import re
import sys
import time
from pathlib import Path
from typing import Dict, List

import numpy as np
from loguru import logger
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from tqdm import tqdm

# Добавляем src в path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.core.pipeline import DiagramRecognitionPipeline
from src.utils.metrics import calculate_cer


class DiagramEvaluator:
    """Класс для оценки качества системы."""
    
    def __init__(self, test_data_dir: Path):
        """
        Инициализация evaluator.
        
        Args:
            test_data_dir: Путь к директории с тестовыми данными
        """
        self.test_data_dir = test_data_dir
        self.test_images_dir = test_data_dir / "test"
        self.reference_file = self.test_images_dir / "test.txt"
        
        self.pipeline = DiagramRecognitionPipeline()
        self.results = []
    
    def load_reference_data(self) -> Dict[str, str]:
        """
        Загружает эталонные описания из test.txt.
        
        Returns:
            Словарь {filename: reference_description}
        """
        logger.info(f"Загрузка эталонных данных из {self.reference_file}")
        
        if not self.reference_file.exists():
            logger.error(f"Файл {self.reference_file} не найден")
            return {}
        
        references = {}
        current_file = None
        current_lines = []
        
        with open(self.reference_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                
                if not line:
                    continue
                
                # Проверяем, это название файла или описание
                if line.endswith('.png') or line.endswith('.jpg'):
                    # Сохраняем предыдущее описание
                    if current_file and current_lines:
                        references[current_file] = '\n'.join(current_lines)
                    
                    current_file = line
                    current_lines = []
                else:
                    current_lines.append(line)
            
            # Сохраняем последнее описание
            if current_file and current_lines:
                references[current_file] = '\n'.join(current_lines)
        
        logger.info(f"Загружено {len(references)} эталонных описаний")
        return references
    
    def evaluate_all(self) -> Dict:
        """
        Оценивает систему на всех тестовых изображениях.
        
        Returns:
            Сводные метрики
        """
        # Загружаем эталонные данные
        references = self.load_reference_data()
        
        if not references:
            logger.error("Нет эталонных данных для оценки")
            return {}
        
        # Находим тестовые изображения
        test_images = list(self.test_images_dir.glob("*.png")) + \
                     list(self.test_images_dir.glob("*.jpg"))
        
        # Фильтруем только те, для которых есть референсы
        test_images = [img for img in test_images if img.name in references]
        
        logger.info(f"Найдено {len(test_images)} тестовых изображений")
        
        # Оцениваем каждое изображение
        for image_path in tqdm(test_images, desc="Evaluating"):
            result = self._evaluate_single(
                image_path,
                references[image_path.name]
            )
            self.results.append(result)
        
        # Вычисляем сводные метрики
        summary = self._calculate_summary()
        
        return summary
    
    def _evaluate_single(self, image_path: Path, reference: str) -> Dict:
        """
        Оценивает одно изображение.
        
        Args:
            image_path: Путь к изображению
            reference: Эталонное описание
            
        Returns:
            Результаты оценки
        """
        logger.debug(f"Оценка {image_path.name}")
        
        start_time = time.time()
        
        try:
            # Обрабатываем через pipeline
            result = self.pipeline.process(str(image_path))
            
            processing_time = time.time() - start_time
            
            if result['status'] == 'success':
                data = result['data']
                
                # Извлекаем описание
                description = data.get('description', '')
                
                # Простое сравнение текстов (можно улучшить)
                # Для полноценной оценки нужны метрики BLEU/ROUGE
                similarity = self._calculate_text_similarity(reference, description)
                
                return {
                    'filename': image_path.name,
                    'status': 'success',
                    'processing_time': processing_time,
                    'blocks_detected': data['metadata']['blocks_detected'],
                    'connections': data['metadata']['connections'],
                    'description_length': len(description),
                    'reference_length': len(reference),
                    'similarity_score': similarity,
                    'meets_time_requirement': processing_time <= 20.0
                }
            else:
                return {
                    'filename': image_path.name,
                    'status': 'error',
                    'processing_time': processing_time,
                    'error': result.get('error', {}).get('message', 'Unknown error')
                }
                
        except Exception as e:
            logger.error(f"Ошибка при оценке {image_path.name}: {e}")
            return {
                'filename': image_path.name,
                'status': 'exception',
                'processing_time': time.time() - start_time,
                'error': str(e)
            }
    
    def _calculate_text_similarity(self, text1: str, text2: str) -> float:
        """
        Вычисляет похожесть двух текстов через TF-IDF и cosine similarity.
        
        Args:
            text1: Первый текст (референс)
            text2: Второй текст (сгенерированный)
            
        Returns:
            Оценка похожести от 0 до 1
        """
        # Нормализуем тексты
        t1 = self._normalize_text(text1)
        t2 = self._normalize_text(text2)
        
        if not t1 or not t2:
            return 0.0
        
        try:
            # TF-IDF векторизация
            vectorizer = TfidfVectorizer(
                lowercase=True,
                token_pattern=r'\b\w+\b',
                min_df=1
            )
            
            # Создаём матрицу TF-IDF для обоих текстов
            tfidf_matrix = vectorizer.fit_transform([t1, t2])
            
            # Вычисляем cosine similarity
            similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
            
            return float(similarity)
            
        except Exception as e:
            logger.warning(f"Ошибка при вычислении TF-IDF similarity: {e}")
            # Fallback на простую метрику
            return self._calculate_jaccard_similarity(t1, t2)
    
    def _normalize_text(self, text: str) -> str:
        """
        Нормализует текст для сравнения.
        
        Args:
            text: Исходный текст
            
        Returns:
            Нормализованный текст
        """
        # Нижний регистр
        text = text.lower().strip()
        
        # Удаляем лишние пробелы и символы
        text = re.sub(r'\s+', ' ', text)
        text = re.sub(r'[^\w\s.,;:!?()\-]', '', text, flags=re.UNICODE)
        
        return text
    
    def _calculate_jaccard_similarity(self, text1: str, text2: str) -> float:
        """
        Fallback метрика: Jaccard similarity на словах.
        
        Args:
            text1: Первый текст
            text2: Второй текст
            
        Returns:
            Jaccard similarity score
        """
        words1 = set(text1.split())
        words2 = set(text2.split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = len(words1 & words2)
        union = len(words1 | words2)
        
        return intersection / union if union > 0 else 0.0
    
    def _calculate_summary(self) -> Dict:
        """
        Вычисляет сводные метрики по всем результатам.
        
        Returns:
            Словарь со сводными метриками
        """
        if not self.results:
            return {}
        
        # Фильтруем успешные результаты
        successful = [r for r in self.results if r['status'] == 'success']
        
        if not successful:
            return {
                'total_images': len(self.results),
                'successful': 0,
                'failed': len(self.results),
                'success_rate': 0.0
            }
        
        # Метрики времени
        times = [r['processing_time'] for r in successful]
        
        # Метрики детекции
        blocks = [r['blocks_detected'] for r in successful]
        connections = [r['connections'] for r in successful]
        
        # Метрики качества
        similarities = [r['similarity_score'] for r in successful]
        
        # Проверка требований
        meets_time = sum(1 for r in successful if r['meets_time_requirement'])
        
        summary = {
            'total_images': len(self.results),
            'successful': len(successful),
            'failed': len(self.results) - len(successful),
            'success_rate': len(successful) / len(self.results),
            
            'processing_time': {
                'mean': np.mean(times),
                'median': np.median(times),
                'min': np.min(times),
                'max': np.max(times),
                'p95': np.percentile(times, 95),
                'p99': np.percentile(times, 99)
            },
            
            'detection': {
                'avg_blocks': np.mean(blocks),
                'avg_connections': np.mean(connections)
            },
            
            'quality': {
                'avg_similarity': np.mean(similarities),
                'min_similarity': np.min(similarities),
                'max_similarity': np.max(similarities)
            },
            
            'requirements': {
                'meets_time_requirement': meets_time,
                'time_requirement_rate': meets_time / len(successful)
            }
        }
        
        return summary
    
    def save_results(self, output_file: Path):
        """
        Сохраняет результаты в JSON файл.
        
        Args:
            output_file: Путь к выходному файлу
        """
        summary = self._calculate_summary()
        
        output_data = {
            'summary': summary,
            'detailed_results': self.results
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Результаты сохранены в {output_file}")
    
    def print_summary(self):
        """Выводит сводку в консоль."""
        summary = self._calculate_summary()
        
        print("\n" + "=" * 60)
        print("СВОДКА ОЦЕНКИ КАЧЕСТВА")
        print("=" * 60)
        
        print(f"\nОбщие результаты:")
        print(f"  Всего изображений: {summary['total_images']}")
        print(f"  Успешно обработано: {summary['successful']}")
        print(f"  Ошибок: {summary['failed']}")
        print(f"  Success rate: {summary['success_rate']:.1%}")
        
        if 'processing_time' in summary:
            print(f"\nВремя обработки:")
            print(f"  Среднее: {summary['processing_time']['mean']:.2f}s")
            print(f"  Медиана: {summary['processing_time']['median']:.2f}s")
            print(f"  Min: {summary['processing_time']['min']:.2f}s")
            print(f"  Max: {summary['processing_time']['max']:.2f}s")
            print(f"  P95: {summary['processing_time']['p95']:.2f}s")
            print(f"  P99: {summary['processing_time']['p99']:.2f}s")
        
        if 'detection' in summary:
            print(f"\nДетекция:")
            print(f"  Среднее блоков: {summary['detection']['avg_blocks']:.1f}")
            print(f"  Среднее связей: {summary['detection']['avg_connections']:.1f}")
        
        if 'quality' in summary:
            print(f"\nКачество:")
            print(f"  Средняя похожесть: {summary['quality']['avg_similarity']:.2%}")
        
        if 'requirements' in summary:
            print(f"\nСоответствие требованиям:")
            print(f"  Обработка < 20s: {summary['requirements']['meets_time_requirement']}/{summary['successful']}")
            print(f"  Rate: {summary['requirements']['time_requirement_rate']:.1%}")
        
        print("\n" + "=" * 60)


def main():
    """Главная функция для запуска оценки."""
    # Настройка логирования
    logger.remove()
    logger.add(
        sys.stderr,
        format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>",
        level="INFO"
    )
    
    # Путь к тестовым данным
    base_dir = Path(__file__).parent.parent.parent
    test_data_dir = base_dir / "Диаграммы. 2 часть"
    
    if not test_data_dir.exists():
        logger.error(f"Директория с тестовыми данными не найдена: {test_data_dir}")
        return
    
    logger.info("Запуск оценки качества системы")
    logger.info(f"Тестовые данные: {test_data_dir}")
    
    # Создаём evaluator
    evaluator = DiagramEvaluator(test_data_dir)
    
    # Запускаем оценку
    evaluator.evaluate_all()
    
    # Выводим сводку
    evaluator.print_summary()
    
    # Сохраняем результаты
    output_file = base_dir / "evaluation_results.json"
    evaluator.save_results(output_file)
    
    logger.info("Оценка завершена")


if __name__ == "__main__":
    main()
