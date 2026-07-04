"""
Unit tests for dependency_service — import analysis and classification.
"""
import os
import tempfile
import pytest
from app.services.dependency_service import extract_dependency_metrics


SOURCE_WITH_IMPORTS = '''\
import os
import json
from collections import OrderedDict
import requests
from app.services import radon_service
'''

SOURCE_NO_IMPORTS = '''\
x = 1
y = 2
z = x + y
'''

SOURCE_SYNTAX_ERROR = '''\
def broken(
'''


class TestDependencyMetrics:
    def test_basic_import_counting(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            result = extract_dependency_metrics(
                SOURCE_WITH_IMPORTS, "test.py", tmpdir
            )
            assert result is not None
            assert result["imports_count"] >= 4
            assert result["stdlib_imports"] >= 3  # os, json, collections
            assert result["fan_out"] >= 4

    def test_no_imports(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            result = extract_dependency_metrics(
                SOURCE_NO_IMPORTS, "test.py", tmpdir
            )
            assert result is not None
            assert result["imports_count"] == 0
            assert result["stdlib_imports"] == 0
            assert result["third_party_imports"] == 0
            assert result["internal_imports"] == 0
            assert result["fan_out"] == 0

    def test_syntax_error_returns_none(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            result = extract_dependency_metrics(
                SOURCE_SYNTAX_ERROR, "test.py", tmpdir
            )
            assert result is None

    def test_internal_import_detection(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create a package to simulate internal imports
            pkg_dir = os.path.join(tmpdir, "mypackage")
            os.makedirs(pkg_dir)
            with open(os.path.join(pkg_dir, "__init__.py"), "w") as f:
                f.write("")

            source = "from mypackage import something"
            result = extract_dependency_metrics(source, "test.py", tmpdir)
            assert result is not None
            assert result["internal_imports"] >= 1

    def test_returns_expected_keys(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            result = extract_dependency_metrics(
                SOURCE_WITH_IMPORTS, "test.py", tmpdir
            )
            expected_keys = {
                "imports_count", "stdlib_imports", "third_party_imports",
                "internal_imports", "fan_out"
            }
            assert expected_keys == set(result.keys())
