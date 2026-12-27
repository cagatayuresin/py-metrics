"""Tests for relative imports, module cache, and fan-in."""

from app.services.dependency_service import (
    compute_fan_in,
    extract_dependency_metrics,
    module_name_from_path,
)


def test_relative_import_counts_as_internal(tmp_path):
    source = "from .helpers import util\nfrom . import config\n"
    result = extract_dependency_metrics(source, "pkg/mod.py", str(tmp_path))
    assert result["internal_imports"] == 2
    assert result["imports_count"] == 2


def test_module_name_from_path():
    assert module_name_from_path("flask/app.py") == "flask.app"
    assert module_name_from_path("flask/__init__.py") == "flask"
    assert module_name_from_path("src/pkg/mod.py") == "pkg.mod"


def test_compute_fan_in():
    file_imports = {
        "pkg/app.py": ["pkg.helpers"],
        "pkg/helpers.py": ["os"],
        "pkg/cli.py": ["pkg.app", "pkg.helpers"],
    }
    fan_in = compute_fan_in(file_imports)
    assert fan_in["pkg/helpers.py"] == 2
    assert fan_in["pkg/app.py"] == 1
    assert fan_in["pkg/cli.py"] == 0
