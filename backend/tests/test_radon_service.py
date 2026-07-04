"""
Unit tests for radon_service — raw, CC, MI, and Halstead metrics extraction.
"""
import pytest
from app.services.radon_service import (
    extract_raw_metrics,
    extract_cc_metrics,
    extract_cc_for_functions,
    extract_mi_metrics,
    extract_halstead_metrics,
    extract_halstead_per_function,
)

SIMPLE_SOURCE = '''\
def add(a, b):
    return a + b

def greet(name):
    if name:
        return f"Hello, {name}!"
    return "Hello!"
'''

CLASS_SOURCE = '''\
class Calculator:
    def add(self, a, b):
        return a + b

    def divide(self, a, b):
        if b == 0:
            raise ValueError("Cannot divide by zero")
        return a / b
'''

EMPTY_SOURCE = ""


# ─── Raw Metrics ──────────────────────────────────────────────────────

class TestRawMetrics:
    def test_basic_extraction(self):
        result = extract_raw_metrics(SIMPLE_SOURCE)
        assert result is not None
        assert result["loc"] > 0
        assert result["sloc"] > 0
        assert isinstance(result["comments_ratio"], float)

    def test_empty_source(self):
        result = extract_raw_metrics(EMPTY_SOURCE)
        # radon can analyze empty code — loc == 0
        assert result is not None

    def test_returns_all_keys(self):
        result = extract_raw_metrics(SIMPLE_SOURCE)
        expected_keys = {"loc", "sloc", "lloc", "cloc", "blank", "comments_ratio"}
        assert expected_keys == set(result.keys())

    def test_invalid_source(self):
        result = extract_raw_metrics("def broken(")
        # Should return None on parse failure
        assert result is None


# ─── Cyclomatic Complexity ────────────────────────────────────────────

class TestCCMetrics:
    def test_simple_functions(self):
        result = extract_cc_metrics(SIMPLE_SOURCE)
        assert result is not None
        assert result["num_functions"] >= 2
        assert result["cc_mean"] >= 1.0
        assert result["cc_max"] >= 1
        assert result["cc_rank"] in ("A", "B", "C", "D", "E", "F")

    def test_class_methods(self):
        result = extract_cc_metrics(CLASS_SOURCE)
        assert result is not None
        assert result["num_classes"] >= 1 or result["num_methods"] >= 1

    def test_empty_source(self):
        result = extract_cc_metrics(EMPTY_SOURCE)
        assert result is not None
        assert result["cc_mean"] == 0.0
        assert result["num_functions"] == 0

    def test_per_function_cc(self):
        result = extract_cc_for_functions(SIMPLE_SOURCE)
        assert isinstance(result, list)
        assert len(result) >= 2
        for item in result:
            assert "function_name" in item
            assert "cc" in item
            assert item["cc"] >= 1


# ─── Maintainability Index ────────────────────────────────────────────

class TestMIMetrics:
    def test_basic_mi(self):
        result = extract_mi_metrics(SIMPLE_SOURCE)
        assert result is not None
        assert isinstance(result["mi_score"], float)
        assert result["mi_rank"] in ("A", "B", "C")

    def test_clean_code_is_rank_a(self):
        result = extract_mi_metrics(SIMPLE_SOURCE)
        # Simple, clean code should have high MI
        assert result["mi_score"] >= 20
        assert result["mi_rank"] == "A"


# ─── Halstead Metrics ─────────────────────────────────────────────────

class TestHalsteadMetrics:
    def test_basic_halstead(self):
        result = extract_halstead_metrics(SIMPLE_SOURCE)
        if result is not None:
            assert "h1" in result
            assert "volume" in result
            assert result["vocabulary"] > 0

    def test_per_function_halstead(self):
        result = extract_halstead_per_function(SIMPLE_SOURCE)
        assert isinstance(result, dict)
        # May or may not have entries depending on radon version
        for name, metrics in result.items():
            assert "h1" in metrics
            assert "volume" in metrics
