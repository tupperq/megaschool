"""Утилиты для работы с изображениями."""

import base64
from io import BytesIO
from pathlib import Path
from typing import Union

import numpy as np
from PIL import Image


def load_image(image_source: Union[str, Path, bytes, np.ndarray]) -> np.ndarray:
    """
    Загружает изображение из различных источников.
    
    Args:
        image_source: Путь к файлу, байты, base64 или numpy array
        
    Returns:
        Изображение в формате numpy array (RGB)
    """
    if isinstance(image_source, np.ndarray):
        return image_source
    
    if isinstance(image_source, (str, Path)):
        # Проверка на base64
        if isinstance(image_source, str) and image_source.startswith('data:image'):
            # Извлекаем base64 часть
            base64_str = image_source.split(',')[1]
            image_bytes = base64.b64decode(base64_str)
            return load_image(image_bytes)
        
        # Загрузка из файла через PIL
        try:
            pil_img = Image.open(str(image_source))
            # Конвертируем в RGB если нужно
            if pil_img.mode != 'RGB':
                pil_img = pil_img.convert('RGB')
            return np.array(pil_img)
        except Exception as e:
            raise ValueError(f"Не удалось загрузить изображение: {image_source}. Ошибка: {e}")
    
    if isinstance(image_source, bytes):
        # Загрузка из байтов через PIL
        try:
            pil_img = Image.open(BytesIO(image_source))
            if pil_img.mode != 'RGB':
                pil_img = pil_img.convert('RGB')
            return np.array(pil_img)
        except Exception as e:
            raise ValueError(f"Не удалось декодировать изображение из байтов. Ошибка: {e}")
    
    raise TypeError(f"Неподдерживаемый тип изображения: {type(image_source)}")


def resize_image(image: np.ndarray, max_size: int = 2048) -> np.ndarray:
    """
    Изменяет размер изображения, сохраняя пропорции.
    
    Args:
        image: Исходное изображение
        max_size: Максимальный размер по большей стороне
        
    Returns:
        Изображение с измененным размером
    """
    height, width = image.shape[:2]
    
    if max(height, width) <= max_size:
        return image
    
    # Вычисляем новые размеры
    if height > width:
        new_height = max_size
        new_width = int(width * (max_size / height))
    else:
        new_width = max_size
        new_height = int(height * (max_size / width))
    
    # Используем PIL для resize
    pil_img = Image.fromarray(image)
    pil_img = pil_img.resize((new_width, new_height), Image.Resampling.LANCZOS)
    return np.array(pil_img)


def image_to_base64(image: np.ndarray, format: str = 'png') -> str:
    """
    Конвертирует изображение в base64 строку.
    
    Args:
        image: Изображение в формате numpy array (RGB)
        format: Формат изображения (png, jpg)
        
    Returns:
        Base64 строка изображения
    """
    pil_image = Image.fromarray(image)
    buffered = BytesIO()
    pil_image.save(buffered, format=format.upper())
    img_str = base64.b64encode(buffered.getvalue()).decode()
    
    return f"data:image/{format};base64,{img_str}"
