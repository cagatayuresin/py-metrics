"""Tests for Ruff, Bandit, dependency audit, maintainability, and Pylint helpers."""

import json
from types import SimpleNamespace
from unittest.mock import patch

from app.services import (
    bandit_service,
    dependency_audit_service,
    maintainability_service,
    pylint_service,
    ruff_service,
)


def test_pylint_parse_score():
    assert pylint_service._parse_score("Your code has been rated at 8.50/10") == 8.5
    assert pylint_service._parse_score("no score here") is None


def test_ruff_metrics_from_json(tmp_path):
    target = tmp_path / "mod.py"
    target.write_text("import os\n", encoding="utf-8")
    payload = json.dumps(
        [
            {"code": "F401", "filename": str(target)},
            {"code": "W291", "filename": str(target)},
        ]
    )
    completed = SimpleNamespace(stdout=payload, stderr="", returncode=0)
    with patch("app.services.ruff_service.subprocess.run", return_value=completed) as run:
        result = ruff_service.extract_ruff_metrics(str(target))
    assert "--isolated" in run.call_args.args[0]
    assert result["ruff_issues"] == 2
    assert result["ruff_errors"] == 1
    assert result["ruff_warnings"] == 1


def test_bandit_metrics_from_json(tmp_path):
    target = tmp_path / "mod.py"
    target.write_text("eval('1')\n", encoding="utf-8")
    payload = json.dumps(
        {
            "results": [
                {"issue_severity": "HIGH"},
                {"issue_severity": "LOW"},
            ]
        }
    )
    completed = SimpleNamespace(stdout=payload, stderr="")
    with patch("app.services.bandit_service.subprocess.run", return_value=completed):
        result = bandit_service.extract_bandit_metrics(str(target))
    assert result["bandit_high"] == 1
    assert result["bandit_low"] == 1
    assert result["bandit_issues"] == 2


def test_find_requirements_manifest(tmp_path):
    (tmp_path / "requirements.txt").write_text(
        "flask==3.0.0\n# comment\nrequests\n", encoding="utf-8"
    )
    manifest, count = dependency_audit_service.find_dependency_manifest(str(tmp_path))
    assert manifest == "requirements.txt"
    assert count == 2


def test_find_pyproject_manifest(tmp_path):
    (tmp_path / "pyproject.toml").write_text(
        '[project]\ndependencies = [\n  "flask>=3",\n  "radon",\n]\n',
        encoding="utf-8",
    )
    manifest, count = dependency_audit_service.find_dependency_manifest(str(tmp_path))
    assert manifest == "pyproject.toml"
    assert count == 2


def test_audit_skips_when_disabled(tmp_path):
    (tmp_path / "requirements.txt").write_text("flask\n", encoding="utf-8")
    result = dependency_audit_service.audit_project_dependencies(str(tmp_path))
    assert result["declared_dependencies"] == 1
    assert result["dependency_audit_status"] == "skipped"


def test_maintainability_score_blends_signals():
    rows = [
        {"mi_score": 80, "pylint_score": 8, "sloc": 100, "ruff_issues": 1, "bandit_high": 0},
        {"mi_score": 60, "pylint_score": 7, "sloc": 50, "ruff_issues": 0, "bandit_high": 0},
    ]
    score = maintainability_service.compute_maintainability_score(rows)
    assert score is not None
    assert 0 <= score <= 100


def test_maintainability_score_empty():
    assert maintainability_service.compute_maintainability_score([]) is None
