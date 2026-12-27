"""Tests for CSV export."""

import csv
import os
import zipfile

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models.db_models import Analysis, ClassMetric, FileMetric, FunctionMetric
from app.services.csv_service import generate_csvs


def _session(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path}/test.db")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    session._test_engine = engine  # keep a handle so tests can dispose it
    return session


def test_generate_csvs_writes_expected_files(tmp_path):
    db = _session(tmp_path)
    analysis = Analysis(
        repo_url="https://github.com/pallets/flask",
        repo_name="flask",
        branch="main",
        commit_hash="a" * 40,
        status="done",
        declared_dependencies=3,
        dependency_manifest="pyproject.toml",
        dependency_audit_status="skipped",
        maintainability_score=81.5,
        total_ruff_issues=2,
        total_bandit_high=0,
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    db.add(
        FileMetric(
            analysis_id=analysis.id,
            file_path="/tmp/flask/app.py",
            relative_path="app.py",
            loc=10,
            sloc=8,
            mi_score=70.0,
            pylint_score=8.0,
            ruff_issues=2,
            bandit_high=0,
            fan_in=1,
            fan_out=2,
        )
    )
    db.add(
        ClassMetric(
            analysis_id=analysis.id,
            file_path="/tmp/flask/app.py",
            relative_path="app.py",
            class_name="App",
            wmc=3,
        )
    )
    db.add(
        FunctionMetric(
            analysis_id=analysis.id,
            file_path="/tmp/flask/app.py",
            relative_path="app.py",
            function_name="create_app",
            cc=2,
        )
    )
    db.commit()

    out = tmp_path / "outputs"
    result = generate_csvs(db, analysis.id, str(out))
    assert os.path.isfile(result["file"])
    assert os.path.isfile(result["summary"])
    assert os.path.isfile(result["all"])

    with open(result["file"], encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert rows[0]["relative_path"] == "app.py"
    assert rows[0]["ruff_issues"] == "2"
    assert rows[0]["branch"] == "main"
    assert rows[0]["commit_hash"] == "a" * 40
    assert "fan_in" in rows[0]

    with zipfile.ZipFile(result["all"]) as archive:
        members = archive.namelist()
    assert any(name.endswith("__file.csv") for name in members)
    assert any("ref-main" in name and "sha-" in name for name in members)

    with open(result["summary"], encoding="utf-8") as handle:
        summary = list(csv.DictReader(handle))[0]
    assert summary["maintainability_score"] == "81.5"
    assert summary["declared_dependencies"] == "3"
    db.close()
    db._test_engine.dispose()


def test_generate_csvs_missing_analysis(tmp_path):
    db = _session(tmp_path)
    with pytest.raises(ValueError):
        generate_csvs(db, 999, str(tmp_path / "out"))
    db.close()
    db._test_engine.dispose()
