"""LLM сервис для генерации описаний диаграмм через Ollama."""

import json
import base64
from io import BytesIO
from typing import Dict, List, Optional

import requests
import numpy as np
from PIL import Image
from loguru import logger

from src.core.config import settings


class LLMService:
    """Сервис для работы с локальной LLM через Ollama."""
    
    def __init__(self, base_url: str = None, model: str = None):
        """
        Инициализация LLM сервиса.
        
        Args:
            base_url: URL Ollama API (по умолчанию из настроек)
            model: Название модели (по умолчанию из настроек)
        """
        self.base_url = base_url or settings.ollama_base_url
        self.model = model or settings.ollama_model
        self.temperature = settings.llm_temperature
        self.max_tokens = settings.llm_max_tokens
        
        logger.info(f"LLM сервис инициализирован: {self.base_url}, модель: {self.model}")
        
        # Проверяем доступность Ollama
        self._check_availability()
    
    def _check_availability(self):
        """Проверяет доступность Ollama."""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                models = response.json().get('models', [])
                model_names = [m['name'] for m in models]
                logger.info(f"Ollama доступна. Модели: {model_names}")
                
                # Проверяем наличие нужной модели
                if not any(self.model in name for name in model_names):
                    logger.warning(f"Модель {self.model} не найдена. "
                                 f"Выполните: ollama pull {self.model}")
            else:
                logger.warning("Ollama API не отвечает корректно")
        except Exception as e:
            logger.warning(f"Не удалось подключиться к Ollama: {e}")
            logger.warning("Убедитесь, что Ollama запущена: ollama serve")
    
    def analyze_diagram_image(self, image: np.ndarray, 
                            diagram_type: str = "auto",
                            detail_level: str = "detailed") -> Dict:
        """
        Анализирует диаграмму и возвращает нумерованный список шагов на русском.
        
        Args:
            image: Изображение диаграммы (numpy array)
            diagram_type: Тип диаграммы (auto, bpmn, uml, flowchart)
            detail_level: Уровень детализации (brief, detailed)
            
        Returns:
            Словарь с нумерованным списком шагов
        """
        logger.info(f"Анализ диаграммы через multimodal LLM")
        
        # Конвертируем image в base64
        pil_image = Image.fromarray(image)
        buffered = BytesIO()
        pil_image.save(buffered, format="PNG")
        img_base64 = base64.b64encode(buffered.getvalue()).decode('utf-8')
        
        # Промпт для извлечения текста с диаграммы
        prompt = self._build_multimodal_prompt()
        
        url = f"{self.base_url}/api/generate"
        
        payload = {
            "model": self.model,
            "prompt": prompt,
            "images": [img_base64],
            "stream": False,
            "options": {
                "temperature": 0.2,
                "num_predict": 512,  # Ограничиваем чтобы избежать повторов
                "repeat_penalty": 1.5  # Штраф за повторы
            }
        }
        
        try:
            logger.debug("Отправка изображения к multimodal LLM")
            
            response = requests.post(
                url,
                json=payload,
                timeout=120
            )
            
            if response.status_code == 200:
                result = response.json()
                generated_text = result.get('response', '')
                logger.info(f"LLM ответ получен (длина: {len(generated_text)} символов)")
                logger.debug(f"Сырой ответ: {generated_text}")
                
                # Парсим нумерованный список
                steps = self._parse_numbered_list(generated_text)
                
                return {
                    'steps': steps,
                    'raw_text': generated_text
                }
            else:
                logger.error(f"Ошибка LLM API: {response.status_code} - {response.text}")
                return self._fallback_result()
                
        except requests.Timeout:
            logger.error("Timeout при запросе к LLM")
            return self._fallback_result()
        except Exception as e:
            logger.error(f"Ошибка при анализе изображения: {e}")
            return self._fallback_result()
    
    def _build_multimodal_prompt(self) -> str:
        """Промпт для извлечения текста с диаграммы в виде нумерованного списка."""
        
        # Qwen3-VL хорошо понимает русский, используем русский промпт
        prompt = """Внимательно посмотри на изображение диаграммы.

Твоя задача: прочитай и извлеки ВЕСЬ текст из блоков диаграммы, затем составь нумерованный список.

ВАЖНЫЕ ПРАВИЛА:
- Извлекай ТОЧНЫЙ текст из каждого блока, как он написан
- Сохраняй русский текст на русском языке
- Нумеруй шаги в порядке выполнения процесса (сверху вниз, слева направо)
- Включай ТОЛЬКО текст, который реально видишь на изображении
- НЕ повторяй одинаковые шаги
- НЕ придумывай текст, которого нет на изображении
- Каждый уникальный блок должен быть в списке ОДИН раз

Формат ответа - ТОЛЬКО нумерованный список:
1. [текст из первого блока]
2. [текст из второго блока]
3. [текст из третьего блока]

Начни сразу с нумерованного списка, без вступлений и пояснений."""
        
        return prompt
    
    def _parse_numbered_list(self, text: str) -> List[str]:
        """Парсит нумерованный список из текста LLM и убирает дубликаты."""
        import re
        
        steps = []
        seen = set()  # Для отслеживания дубликатов
        lines = text.strip().split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Ищем строки вида "N. текст" или "N) текст"
            match = re.match(r'^\d+[\.\)]\s*(.+)$', line)
            if match:
                step_text = match.group(1).strip()
                
                # Пропускаем пустые и дубликаты
                if step_text and step_text.lower() not in seen:
                    seen.add(step_text.lower())
                    steps.append(step_text)
        
        return steps
    def _fallback_result(self) -> Dict:
        """Fallback результат при ошибке."""
        return {
            'steps': [],
            'raw_text': 'Не удалось проанализировать диаграмму'
        }
    
    def generate(self, prompt: str, system_prompt: Optional[str] = None,
                temperature: Optional[float] = None,
                max_tokens: Optional[int] = None) -> str:
        """
        Генерирует текст через LLM.
        
        Args:
            prompt: Основной промпт
            system_prompt: Системный промпт (опционально)
            temperature: Температура генерации (опционально)
            max_tokens: Максимум токенов (опционально)
            
        Returns:
            Сгенерированный текст
        """
        url = f"{self.base_url}/api/generate"
        
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature or self.temperature,
                "num_predict": max_tokens or self.max_tokens
            }
        }
        
        if system_prompt:
            payload["system"] = system_prompt
        
        try:
            logger.debug(f"Отправка запроса к LLM (длина промпта: {len(prompt)} символов)")
            
            response = requests.post(
                url,
                json=payload,
                timeout=settings.llm_timeout
            )
            
            if response.status_code == 200:
                result = response.json()
                generated_text = result.get('response', '')
                logger.debug(f"LLM ответ получен (длина: {len(generated_text)} символов)")
                return generated_text
            else:
                logger.error(f"Ошибка LLM API: {response.status_code} - {response.text}")
                return ""
                
        except requests.Timeout:
            logger.error(f"Timeout при запросе к LLM ({settings.llm_timeout}s)")
            return ""
        except Exception as e:
            logger.error(f"Ошибка при генерации: {e}")
            return ""
    
    def generate_diagram_description(self, graph_data: Dict,
                                    diagram_type: str = "auto") -> Dict:
        """
        Генерирует текстовое описание диаграммы.
        
        Args:
            graph_data: Данные графа (от graph_builder.generate_description_data())
            diagram_type: Тип диаграммы (auto, bpmn, uml, flowchart)
            
        Returns:
            Словарь с описанием и метаданными
        """
        logger.info("Генерация описания диаграммы")
        
        # Определяем тип диаграммы
        if diagram_type == "auto":
            diagram_type = self._detect_diagram_type(graph_data)
        
        # Формируем промпт
        prompt = self._build_description_prompt(graph_data, diagram_type)
        
        # Системный промпт
        system_prompt = (
            "Ты - эксперт по бизнес-процессам и диаграммам. "
            "Твоя задача - создавать чёткие, структурированные описания "
            "процессов на основе данных из диаграмм. "
            "Пиши на русском языке, используй профессиональную терминологию."
        )
        
        # Генерируем описание
        description = self.generate(prompt, system_prompt)
        
        if not description:
            logger.warning("LLM не вернула описание")
            description = self._fallback_description(graph_data)
        
        # Парсим описание в структурированный формат
        structured_description = self._parse_description(description, graph_data)
        
        return {
            'description': description,
            'structured': structured_description,
            'diagram_type': diagram_type,
            'metadata': {
                'num_steps': graph_data.get('total_steps', 0),
                'has_branches': len(graph_data.get('branches', [])) > 0,
                'roles': graph_data.get('roles', [])
            }
        }
    
    def _detect_diagram_type(self, graph_data: Dict) -> str:
        """
        Определяет тип диаграммы на основе данных.
        
        Args:
            graph_data: Данные графа
            
        Returns:
            Тип диаграммы
        """
        # Если есть роли, скорее всего это BPMN
        if graph_data.get('roles'):
            return "bpmn"
        
        # Если много ветвлений, вероятно блок-схема
        if len(graph_data.get('branches', [])) > 2:
            return "flowchart"
        
        # По умолчанию блок-схема
        return "flowchart"
    
    def _build_description_prompt(self, graph_data: Dict, diagram_type: str) -> str:
        """
        Строит промпт для генерации описания.
        
        Args:
            graph_data: Данные графа
            diagram_type: Тип диаграммы
            
        Returns:
            Промпт для LLM
        """
        ordered_steps = graph_data.get('ordered_steps', [])
        branches = graph_data.get('branches', [])
        roles = graph_data.get('roles', [])
        
        # Формируем описание узлов
        nodes_desc = []
        for step in ordered_steps:
            step_num = step['step']
            step_type = step['type']
            step_text = step['text'] or '[без текста]'
            step_role = step['role'] or ''
            
            node_line = f"{step_num}. {step_text}"
            if step_role:
                node_line += f" (Роль: {step_role})"
            if step_type == 'decision':
                node_line += " [Условие]"
            elif step_type == 'event':
                node_line += " [Событие]"
            
            nodes_desc.append(node_line)
        
        nodes_text = '\n'.join(nodes_desc)
        
        # Описание связей
        edges_desc = []
        for step in ordered_steps:
            if step['successors']:
                successors_text = ', '.join(str(s) for s in step['successors'])
                edges_desc.append(f"Шаг {step['step']} → Шаги {successors_text}")
        
        edges_text = '\n'.join(edges_desc) if edges_desc else "Линейная последовательность"
        
        # Описание ветвлений
        branches_text = ""
        if branches:
            branches_lines = []
            for branch in branches:
                decision_text = branch['decision_text'] or '[решение]'
                branches_count = len(branch['branches'])
                branches_lines.append(
                    f"- На шаге '{decision_text}' происходит ветвление на {branches_count} вариантов"
                )
            branches_text = "\n".join(branches_lines)
        
        # Роли
        roles_text = ""
        if roles:
            roles_text = f"\n\nУчастники процесса:\n" + '\n'.join(f"- {role}" for role in roles)
        
        # Собираем промпт
        prompt = f"""Дана {diagram_type.upper()} диаграмма бизнес-процесса.

Узлы процесса:
{nodes_text}

Связи между узлами:
{edges_text}
"""
        
        if branches_text:
            prompt += f"\n\nВетвления:\n{branches_text}"
        
        if roles_text:
            prompt += roles_text
        
        prompt += """

Создай структурированное текстовое описание этого процесса:
1. Опиши последовательность шагов простыми словами
2. Укажи условия ветвления (если есть)
3. Опиши роли участников (если есть)
4. Укажи начало и конец процесса

Формат ответа:
Шаг | Описание | Роль (если применимо)

Описание должно быть понятным для человека, который не видит диаграмму.
"""
        
        return prompt
    
    def _fallback_description(self, graph_data: Dict) -> str:
        """
        Создаёт базовое описание без LLM (fallback).
        
        Args:
            graph_data: Данные графа
            
        Returns:
            Базовое описание
        """
        ordered_steps = graph_data.get('ordered_steps', [])
        
        lines = ["Процесс состоит из следующих шагов:", ""]
        
        for step in ordered_steps:
            step_num = step['step']
            step_text = step['text'] or '[Действие]'
            step_role = step['role']
            
            line = f"{step_num}. {step_text}"
            if step_role:
                line += f" | {step_role}"
            
            lines.append(line)
        
        return '\n'.join(lines)
    
    def _parse_description(self, description: str, graph_data: Dict) -> List[Dict]:
        """
        Парсит описание в структурированный формат.
        
        Args:
            description: Текстовое описание
            graph_data: Данные графа
            
        Returns:
            Список структурированных шагов
        """
        # Простой парсинг по строкам
        lines = description.split('\n')
        
        structured = []
        for line in lines:
            line = line.strip()
            
            # Пропускаем пустые строки и заголовки
            if not line or line.startswith('#') or line.startswith('Шаг |'):
                continue
            
            # Пытаемся распарсить строку вида "N. Текст | Роль"
            parts = line.split('|')
            
            step_text = parts[0].strip()
            role = parts[1].strip() if len(parts) > 1 else None
            
            # Извлекаем номер шага если есть
            step_num = None
            if step_text and step_text[0].isdigit():
                try:
                    step_num = int(step_text.split('.')[0])
                    step_text = '.'.join(step_text.split('.')[1:]).strip()
                except:
                    pass
            
            if step_text:
                structured.append({
                    'step': step_num,
                    'description': step_text,
                    'role': role
                })
        
        return structured


def generate_description(graph_data: Dict, diagram_type: str = "auto") -> Dict:
    """
    Удобная функция для генерации описания диаграммы.
    
    Args:
        graph_data: Данные графа
        diagram_type: Тип диаграммы
        
    Returns:
        Словарь с описанием
    """
    llm = LLMService()
    return llm.generate_diagram_description(graph_data, diagram_type)
