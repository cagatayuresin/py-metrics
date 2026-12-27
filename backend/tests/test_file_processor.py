"""
Unit tests for the file_processor module.
Tests process_file_metrics with real temporary Python files.
"""

import os
import tempfile

import pytest

from app.services.ast_service import ProjectClassRegistry
from app.tasks.file_processor import process_file_metrics


def _build_registry_dict(filepath: str, source: str) -> dict:
    reg = ProjectClassRegistry()
    reg.register_file(filepath, source)
    reg.build_children_map()
    return {"classes": reg.classes, "children": reg.children}


SAMPLE_SOURCE = '''\
import os
import json


class Calculator:
    """A simple calculator class."""

    def __init__(self):
        self.history = []

    def add(self, a, b):
        result = a + b
        self.history.append(result)
        return result

    def divide(self, a, b):
        if b == 0:
            raise ValueError("Division by zero")
        result = a / b
        self.history.append(result)
        return result


def standalone_function(x):
    """A top-level function."""
    if x > 0:
        return x * 2
    return 0
'''


@pytest.fixture
def temp_project():
    """Create a temp project with a sample Python file."""
    with tempfile.TemporaryDirectory() as tmpdir:
        filepath = os.path.join(tmpdir, "calculator.py")
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(SAMPLE_SOURCE)
        yield tmpdir, filepath


class TestProcessFileMetrics:
    def test_successful_extraction(self, temp_project):
        repo_path, filepath = temp_project
        result = process_file_metrics(filepath, repo_path, {})
        assert result is not None
        assert "error" not in result or result.get("error") is None

    def test_file_metric_present(self, temp_project):
        repo_path, filepath = temp_project
        result = process_file_metrics(filepath, repo_path, {})
        fm = result.get("file_metric")
        assert fm is not None
        assert fm["raw"]["loc"] > 0
        assert fm["raw"]["sloc"] > 0

    def test_class_metrics_extracted(self, temp_project):
        repo_path, filepath = temp_project
        reg_dict = _build_registry_dict(filepath, SAMPLE_SOURCE)
        result = process_file_metrics(filepath, repo_path, reg_dict)
        classes = result.get("class_metrics", [])
        assert len(classes) >= 1
        calc = next((c for c in classes if c["class_name"] == "Calculator"), None)
        assert calc is not None
        assert calc["nom"] >= 3  # __init__, add, divide

    def test_function_metrics_extracted(self, temp_project):
        repo_path, filepath = temp_project
        result = process_file_metrics(filepath, repo_path, {})
        functions = result.get("function_metrics", [])
        assert len(functions) >= 1
        # Should include standalone_function and class methods
        func_names = [f["function_name"] for f in functions]
        assert "standalone_function" in func_names or "add" in func_names

    def test_nonexistent_file(self):
        result = process_file_metrics("/nonexistent/file.py", "/nonexistent", {})
        assert result is not None
        assert result.get("error") is not None

    def test_empty_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, "empty.py")
            with open(filepath, "w") as f:
                f.write("")
            result = process_file_metrics(filepath, tmpdir, {})
            assert result is not None
            # Should handle empty files gracefully
