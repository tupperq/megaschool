"""Метрики производительности и качества."""

import time
from contextlib import contextmanager
from typing import Any, Dict

from loguru import logger


class PerformanceMetrics:
    """Класс для сбора метрик производительности."""
    
    def __init__(self):
        self.timings: Dict[str, float] = {}
        self.counters: Dict[str, int] = {}
        self.metadata: Dict[str, Any] = {}
    
    @contextmanager
    def measure(self, name: str):
        """
        Контекстный менеджер для измерения времени выполнения.
        
        Args:
            name: Название измеряемой операции
            
        Usage:
            with metrics.measure("preprocessing"):
                # код для измерения
        """
        start_time = time.time()
        try:
            yield
        finally:
            elapsed = time.time() - start_time
            self.timings[name] = elapsed
            logger.debug(f"{name}: {elapsed:.3f}s")
    
    def count(self, name: str, value: int = 1):
        """
        Увеличивает счётчик.
        
        Args:
            name: Название счётчика
            value: Значение для увеличения
        """
        if name not in self.counters:
            self.counters[name] = 0
        self.counters[name] += value
    
    def set_metadata(self, key: str, value: Any):
        """
        Устанавливает метаданные.
        
        Args:
            key: Ключ метаданных
            value: Значение
        """
        self.metadata[key] = value
    
    def get_total_time(self) -> float:
        """Возвращает общее время выполнения."""
        return sum(self.timings.values())
    
    def to_dict(self) -> Dict[str, Any]:
        """Возвращает все метрики в виде словаря."""
        return {
            "timings": self.timings,
            "counters": self.counters,
            "metadata": self.metadata,
            "total_time": self.get_total_time()
        }
    
    def reset(self):
        """Сбрасывает все метрики."""
        self.timings.clear()
        self.counters.clear()
        self.metadata.clear()
    
    def log_summary(self):
        """Выводит сводку метрик в лог."""
        logger.info("=== Performance Metrics ===")
        logger.info(f"Total time: {self.get_total_time():.3f}s")
        
        if self.timings:
            logger.info("Timings:")
            for name, time_val in sorted(self.timings.items(), 
                                        key=lambda x: x[1], reverse=True):
                logger.info(f"  {name}: {time_val:.3f}s")
        
        if self.counters:
            logger.info("Counters:")
            for name, count in self.counters.items():
                logger.info(f"  {name}: {count}")
        
        if self.metadata:
            logger.info("Metadata:")
            for key, value in self.metadata.items():
                logger.info(f"  {key}: {value}")


def calculate_iou(box1: tuple, box2: tuple) -> float:
    """
    Вычисляет Intersection over Union (IoU) для двух прямоугольников.
    
    Args:
        box1: (x, y, w, h) первый прямоугольник
        box2: (x, y, w, h) второй прямоугольник
        
    Returns:
        IoU значение от 0 до 1
    """
    x1, y1, w1, h1 = box1
    x2, y2, w2, h2 = box2
    
    # Координаты пересечения
    x_left = max(x1, x2)
    y_top = max(y1, y2)
    x_right = min(x1 + w1, x2 + w2)
    y_bottom = min(y1 + h1, y2 + h2)
    
    if x_right < x_left or y_bottom < y_top:
        return 0.0
    
    # Площадь пересечения
    intersection_area = (x_right - x_left) * (y_bottom - y_top)
    
    # Площади прямоугольников
    box1_area = w1 * h1
    box2_area = w2 * h2
    
    # Площадь объединения
    union_area = box1_area + box2_area - intersection_area
    
    return intersection_area / union_area if union_area > 0 else 0.0


def calculate_cer(reference: str, hypothesis: str) -> float:
    """
    Вычисляет Character Error Rate (CER) для OCR.
    
    Args:
        reference: Эталонный текст
        hypothesis: Распознанный текст
        
    Returns:
        CER значение (0 = идеально, 1 = полностью неправильно)
    """
    if len(reference) == 0:
        return 0.0 if len(hypothesis) == 0 else 1.0
    
    # Расстояние Левенштейна
    m, n = len(reference), len(hypothesis)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    
    for i in range(m + 1):
        dp[i][0] = i
    for j in range(n + 1):
        dp[0][j] = j
    
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if reference[i-1] == hypothesis[j-1]:
                dp[i][j] = dp[i-1][j-1]
            else:
                dp[i][j] = 1 + min(dp[i-1][j],    # удаление
                                  dp[i][j-1],      # вставка
                                  dp[i-1][j-1])    # замена
    
    return dp[m][n] / len(reference)
