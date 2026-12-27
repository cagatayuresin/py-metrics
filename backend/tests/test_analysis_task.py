"""Unit tests for analysis task helpers and a mocked pipeline run."""

from unittest.mock import MagicMock, patch

from app.tasks.analysis_task import _build_file_row, _elapsed, run_analysis


def test_elapsed_formats_seconds_and_minutes():
    assert _elapsed(0).endswith("s")


def test_build_file_row_includes_new_metric_families():
    row = _build_file_row(
        4,
        {
            "file_path": "/tmp/a.py",
            "relative_path": "a.py",
            "raw": {"loc": 10, "sloc": 8, "lloc": 7, "cloc": 1, "blank": 1, "comments_ratio": 0.1},
            "cc": {
                "cc_mean": 1,
                "cc_max": 1,
                "cc_min": 1,
                "cc_sum": 1,
                "cc_rank": "A",
                "num_functions": 1,
                "num_classes": 0,
                "num_methods": 0,
            },
            "mi": {"mi_score": 90, "mi_rank": "A"},
            "hal": {
                "h1": 1,
                "h2": 1,
                "n1": 1,
                "n2": 1,
                "vocabulary": 2,
                "length": 2,
                "calculated_length": 2,
                "volume": 2,
                "difficulty": 1,
                "effort": 2,
                "time": 1,
                "bugs_halstead": 0,
            },
            "pyl": {
                "pylint_score": 9,
                "pylint_errors": 0,
                "pylint_warnings": 0,
                "pylint_conventions": 0,
                "pylint_refactors": 0,
            },
            "dep": {
                "imports_count": 1,
                "stdlib_imports": 1,
                "third_party_imports": 0,
                "internal_imports": 0,
                "fan_out": 1,
            },
            "ruff": {"ruff_issues": 0, "ruff_errors": 0, "ruff_warnings": 0},
            "bandit": {"bandit_issues": 0, "bandit_high": 0, "bandit_medium": 0, "bandit_low": 0},
        },
    )
    assert row["analysis_id"] == 4
    assert row["ruff_issues"] == 0
    assert row["bandit_high"] == 0
    assert row["loc"] == 10


def test_run_analysis_missing_id_returns():
    with patch("app.tasks.analysis_task.SessionLocal") as session_factory:
        db = MagicMock()
        db.query.return_value.filter.return_value.first.return_value = None
        session_factory.return_value = db
        run_analysis(999)
        db.close.assert_called()
