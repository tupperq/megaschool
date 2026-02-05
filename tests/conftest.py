"""Общие фикстуры для тестов."""

import sys
from pathlib import Path

import pytest

# Добавляем src в path
sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture(scope="session")
def test_data_dir():
    """Путь к тестовым данным."""
    return Path(__file__).parent.parent / "Диаграммы. 2 часть"


@pytest.fixture(scope="session")
def test_images_dir(test_data_dir):
    """Путь к тестовым изображениям."""
    return test_data_dir / "test"
