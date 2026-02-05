"""Генерация диаграмм из текстового описания (обратная задача)."""

import re
import json
from typing import Dict, Optional

import requests
from loguru import logger

from src.core.config import settings


class DiagramGenerator:
    """
    Генератор диаграмм из текстового описания.
    
    Поддерживает форматы:
    - Mermaid (flowchart, sequence, bpmn-подобные)
    - PlantUML (activity, sequence)
    """
    
    def __init__(self):
        """Инициализация генератора с подключением к Ollama."""
        self.base_url = settings.ollama_base_url
        self.model = settings.ollama_model
        logger.info(f"DiagramGenerator инициализирован (модель: {self.model})")
    
    def generate_from_text(self, description: str, 
                          format: str = "mermaid",
                          diagram_type: str = "flowchart") -> Dict:
        """
        Генерирует диаграмму из текстового описания.
        
        Args:
            description: Текстовое описание процесса
            format: Формат диаграммы (mermaid, plantuml)
            diagram_type: Тип диаграммы (bpmn, flowchart, sequence)
            
        Returns:
            Словарь с кодом диаграммы
        """
        logger.info(f"Генерация {format} диаграммы типа {diagram_type}")
        logger.debug(f"Описание: {description[:200]}...")
        
        try:
            if format == "mermaid":
                diagram_code = self._generate_mermaid(description, diagram_type)
            elif format == "plantuml":
                diagram_code = self._generate_plantuml(description, diagram_type)
            else:
                raise ValueError(f"Неподдерживаемый формат: {format}")
            
            result = {
                'status': 'success',
                'data': {
                    'diagram_code': diagram_code,
                    'format': format,
                    'diagram_type': diagram_type,
                    'preview_url': None
                }
            }
            
            logger.info(f"Диаграмма успешно сгенерирована ({len(diagram_code)} символов)")
            return result
            
        except Exception as e:
            logger.error(f"Ошибка генерации диаграммы: {e}")
            return {
                'status': 'error',
                'data': None,
                'error': {'message': str(e)}
            }
    
    def _call_llm(self, prompt: str, system_prompt: str = None) -> str:
        """Вызов LLM для генерации текста."""
        url = f"{self.base_url}/api/generate"
        
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.3,  # Чуть выше для креативности
                "num_predict": 1024
            }
        }
        
        if system_prompt:
            payload["system"] = system_prompt
        
        try:
            response = requests.post(url, json=payload, timeout=60)
            
            if response.status_code == 200:
                result = response.json()
                return result.get('response', '')
            else:
                logger.error(f"LLM API error: {response.status_code}")
                return ""
        except Exception as e:
            logger.error(f"LLM request failed: {e}")
            return ""
    
    def _generate_mermaid(self, description: str, diagram_type: str) -> str:
        """
        Генерирует Mermaid диаграмму через LLM.
        
        Args:
            description: Текстовое описание процесса
            diagram_type: Тип диаграммы (bpmn, flowchart, sequence)
            
        Returns:
            Mermaid код
        """
        system_prompt = """You are an expert at creating Mermaid diagrams.
Create valid Mermaid syntax for process visualization.
Return ONLY the diagram code without markdown code blocks or explanations.
Use clear node names. Support both English and Russian text in nodes."""
        
        if diagram_type == "bpmn":
            user_prompt = f"""Create a BPMN-style diagram in Mermaid format from this description:

{description}

Use this syntax structure:
graph TD
    Start([Start])
    Task1[Task 1]
    Decision{{Decision?}}
    End([End])
    Start --> Task1
    Task1 --> Decision
    Decision -->|Yes| End

Return only valid Mermaid code without ``` markers."""

        elif diagram_type == "sequence":
            user_prompt = f"""Create a sequence diagram in Mermaid format from this description:

{description}

Use this syntax:
sequenceDiagram
    participant A as Actor 1
    participant B as Actor 2
    A->>B: Action 1
    B->>A: Response 1

Return only valid Mermaid code without ``` markers."""

        else:  # flowchart (default)
            user_prompt = f"""Create a flowchart in Mermaid format from this description:

{description}

Use this syntax:
flowchart TD
    A[Start] --> B[Step 1]
    B --> C{{Condition?}}
    C -->|Yes| D[Step 2]
    C -->|No| E[Alternative]
    D --> F[End]
    E --> F

Return only valid Mermaid code without ``` markers."""
        
        # Генерируем через LLM
        mermaid_code = self._call_llm(user_prompt, system_prompt)
        
        # Очищаем от markdown блоков если LLM их добавила
        mermaid_code = self._clean_code_block(mermaid_code)
        
        # Валидация и fallback
        if not mermaid_code or len(mermaid_code) < 20:
            logger.warning("LLM не вернула корректный Mermaid код, используем fallback")
            mermaid_code = self._fallback_mermaid(description, diagram_type)
        
        return mermaid_code
    
    def _generate_plantuml(self, description: str, diagram_type: str) -> str:
        """
        Генерирует PlantUML диаграмму через LLM.
        
        Args:
            description: Текстовое описание процесса
            diagram_type: Тип диаграммы
            
        Returns:
            PlantUML код
        """
        system_prompt = """You are an expert at creating PlantUML diagrams.
Create valid PlantUML syntax for process visualization.
Return ONLY the diagram code without markdown code blocks.
Always include @startuml and @enduml tags."""
        
        if diagram_type == "sequence":
            user_prompt = f"""Create a PlantUML sequence diagram from this description:

{description}

Example syntax:
@startuml
actor User
participant "System" as S
User -> S: Request
S --> User: Response
@enduml

Return only valid PlantUML code."""

        else:  # activity/flowchart/bpmn
            user_prompt = f"""Create a PlantUML activity diagram from this description:

{description}

Example syntax:
@startuml
start
:Step 1;
if (Condition?) then (yes)
  :Step 2;
else (no)
  :Alternative;
endif
stop
@enduml

Return only valid PlantUML code."""
        
        # Генерируем через LLM
        plantuml_code = self._call_llm(user_prompt, system_prompt)
        
        # Очищаем код
        plantuml_code = self._clean_code_block(plantuml_code)
        
        # Добавляем @startuml/@enduml если LLM их пропустила
        if '@startuml' not in plantuml_code:
            plantuml_code = '@startuml\n' + plantuml_code
        if '@enduml' not in plantuml_code:
            plantuml_code = plantuml_code + '\n@enduml'
        
        return plantuml_code
    
    def _clean_code_block(self, code: str) -> str:
        """
        Очищает код от markdown блоков, вступительных фраз и лишних символов.
        
        Args:
            code: Сырой код от LLM
            
        Returns:
            Очищенный код диаграммы
        """
        if not code:
            return ""
        
        # Удаляем markdown блоки
        code = re.sub(r'```\w*\n?', '', code)
        
        # Удаляем вступительные фразы от LLM
        intro_patterns = [
            r'^Here is.*?:\s*\n?',
            r'^Here\'s.*?:\s*\n?',
            r'^The.*?diagram.*?:\s*\n?',
            r'^Below is.*?:\s*\n?',
            r'^I\'ve created.*?:\s*\n?',
        ]
        for pattern in intro_patterns:
            code = re.sub(pattern, '', code, flags=re.IGNORECASE)
        
        # Для Mermaid: находим начало диаграммы
        mermaid_starts = ['flowchart', 'graph', 'sequenceDiagram', 'classDiagram', 
                         'stateDiagram', 'erDiagram', 'gantt', 'pie']
        for start in mermaid_starts:
            if start in code:
                idx = code.find(start)
                if idx > 0:
                    code = code[idx:]
                break
        
        # Для PlantUML: находим @startuml
        if '@startuml' in code:
            idx = code.find('@startuml')
            if idx > 0:
                code = code[idx:]
        
        return code.strip()
    
    def _fallback_mermaid(self, description: str, diagram_type: str) -> str:
        """
        Создаёт базовую Mermaid диаграмму без LLM.
        
        Args:
            description: Описание
            diagram_type: Тип диаграммы
            
        Returns:
            Базовый Mermaid код
        """
        # Пытаемся извлечь шаги из описания
        lines = description.split('\n')
        steps = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Ищем строки вида "N. Текст" или "Шаг N: Текст"
            match = re.match(r'(\d+)[.\:)\s]+(.+)', line)
            if match:
                step_num = match.group(1)
                step_text = match.group(2).strip()
                # Убираем роли если есть
                step_text = step_text.split('|')[0].strip()
                steps.append((step_num, step_text))
        
        if not steps:
            # Если не нашли шаги, создаём минимальную диаграмму
            return """flowchart TD
    Start([Начало]) --> Process[Процесс]
    Process --> End([Конец])"""
        
        # Создаём простую последовательность
        mermaid_lines = ["flowchart TD"]
        
        for i, (num, text) in enumerate(steps):
            node_id = f"Step{num}"
            # Экранируем текст для Mermaid
            safe_text = text.replace('"', "'").replace('[', '(').replace(']', ')')
            
            if i == 0:
                mermaid_lines.append(f'    Start([Начало]) --> {node_id}["{safe_text}"]')
            else:
                prev_id = f"Step{steps[i-1][0]}"
                mermaid_lines.append(f'    {prev_id} --> {node_id}["{safe_text}"]')
            
            # Последний шаг ведёт к концу
            if i == len(steps) - 1:
                mermaid_lines.append(f'    {node_id} --> End([Конец])')
        
        return '\n'.join(mermaid_lines)


def generate_diagram_from_text(description: str,
                               format: str = "mermaid",
                               diagram_type: str = "flowchart") -> Dict:
    """
    Удобная функция для генерации диаграммы из текста.
    
    Args:
        description: Текстовое описание
        format: Формат (mermaid, plantuml)
        diagram_type: Тип (bpmn, flowchart, sequence)
        
    Returns:
        Результат генерации
    """
    generator = DiagramGenerator()
    return generator.generate_from_text(description, format, diagram_type)
