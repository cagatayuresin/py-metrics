"""
CSV generation service.
Builds CSV files from analysis results stored in the database.
"""

import csv
import logging
import os
import zipfile

from sqlalchemy.orm import Session

from app.models.db_models import Analysis, ClassMetric, FileMetric, FunctionMetric
from app.services.artifact_paths import analysis_output_dir, zip_member_name

logger = logging.getLogger(__name__)

# Column definitions for each CSV
FILE_COLUMNS = [
    "repo_url",
    "repo_name",
    "branch",
    "tag",
    "commit_hash",
    "analysis_date",
    "granularity",
    "file_path",
    "relative_path",
    # Raw metrics
    "loc",
    "sloc",
    "lloc",
    "cloc",
    "blank",
    "comments_ratio",
    # CC aggregates
    "cc_mean",
    "cc_max",
    "cc_min",
    "cc_sum",
    "cc_rank",
    "num_functions",
    "num_classes",
    "num_methods",
    # MI
    "mi_score",
    "mi_rank",
    # Halstead
    "h1",
    "h2",
    "n1",
    "n2",
    "vocabulary",
    "length",
    "calculated_length",
    "volume",
    "difficulty",
    "effort",
    "time",
    "bugs_halstead",
    # Pylint
    "pylint_score",
    "pylint_errors",
    "pylint_warnings",
    "pylint_conventions",
    "pylint_refactors",
    # Dependency
    "imports_count",
    "stdlib_imports",
    "third_party_imports",
    "internal_imports",
    "fan_out",
    "fan_in",
    # Ruff
    "ruff_issues",
    "ruff_errors",
    "ruff_warnings",
    # Bandit
    "bandit_issues",
    "bandit_high",
    "bandit_medium",
    "bandit_low",
]

CLASS_COLUMNS = [
    "repo_url",
    "repo_name",
    "branch",
    "tag",
    "commit_hash",
    "analysis_date",
    "granularity",
    "file_path",
    "relative_path",
    "class_name",
    # OO metrics
    "wmc",
    "dit",
    "noc",
    "cbo",
    "rfc",
    "lcom",
    "nom",
    "nof",
    "nosf",
    "nosm",
    "norm",
    "noc_methods",
    "loc_class",
    # CC aggregates
    "cc_mean",
    "cc_max",
    "cc_sum",
]

FUNCTION_COLUMNS = [
    "repo_url",
    "repo_name",
    "branch",
    "tag",
    "commit_hash",
    "analysis_date",
    "granularity",
    "file_path",
    "relative_path",
    "class_name",
    "function_name",
    "start_line",
    "end_line",
    # CC
    "cc",
    "cc_rank",
    # Halstead
    "h1",
    "h2",
    "n1",
    "n2",
    "vocabulary",
    "length",
    "calculated_length",
    "volume",
    "difficulty",
    "effort",
    "time",
    "bugs_halstead",
]


def generate_csvs(
    db_session: Session,
    analysis_id: int,
    output_dir: str,
) -> dict[str, str]:
    """
    Generate all CSV files for an analysis.
    Returns dict mapping csv_type -> file_path.
    """
    analysis = db_session.query(Analysis).filter(Analysis.id == analysis_id).first()
    if not analysis:
        raise ValueError(f"Analysis {analysis_id} not found")

    # Create output directory. The name is intentionally descriptive because
    # users often inspect generated artifacts directly under ./data/outputs.
    analysis_dir = analysis_output_dir(output_dir, analysis)
    os.makedirs(analysis_dir, exist_ok=True)

    common_data = {
        "repo_url": analysis.repo_url,
        "repo_name": analysis.repo_name,
        "branch": analysis.branch or "",
        "tag": analysis.tag or "",
        "commit_hash": analysis.commit_hash or "",
        "analysis_date": analysis.created_at.isoformat() if analysis.created_at else "",
    }

    result = {}

    # File metrics CSV
    file_path = os.path.join(analysis_dir, "metrics_file.csv")
    file_metrics = db_session.query(FileMetric).filter(FileMetric.analysis_id == analysis_id).all()
    _write_csv(file_path, FILE_COLUMNS, file_metrics, common_data, "file")
    result["file"] = file_path

    # Class metrics CSV
    class_path = os.path.join(analysis_dir, "metrics_class.csv")
    class_metrics = (
        db_session.query(ClassMetric).filter(ClassMetric.analysis_id == analysis_id).all()
    )
    _write_csv(class_path, CLASS_COLUMNS, class_metrics, common_data, "class")
    result["class"] = class_path

    # Function metrics CSV
    func_path = os.path.join(analysis_dir, "metrics_function.csv")
    func_metrics = (
        db_session.query(FunctionMetric).filter(FunctionMetric.analysis_id == analysis_id).all()
    )
    _write_csv(func_path, FUNCTION_COLUMNS, func_metrics, common_data, "function")
    result["function"] = func_path

    # Summary CSV
    summary_path = os.path.join(analysis_dir, "metrics_summary.csv")
    _write_summary_csv(
        summary_path, analysis, file_metrics, class_metrics, func_metrics, common_data
    )
    result["summary"] = summary_path

    # ZIP all
    zip_path = os.path.join(analysis_dir, "all_metrics.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in result.values():
            zf.write(path, zip_member_name(analysis, os.path.basename(path)))
    result["all"] = zip_path

    logger.info(f"Generated CSVs for analysis {analysis_id} in {analysis_dir}")
    return result


def _write_csv(
    filepath: str,
    columns: list[str],
    records: list,
    common_data: dict,
    granularity: str,
):
    """Write a CSV file from ORM records."""
    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()

        for record in records:
            row = {**common_data, "granularity": granularity}
            for col in columns:
                if col in row:
                    continue
                val = getattr(record, col, None)
                row[col] = val if val is not None else ""
            writer.writerow(row)


def _write_summary_csv(
    filepath: str,
    analysis: Analysis,
    file_metrics: list,
    class_metrics: list,
    func_metrics: list,
    common_data: dict,
):
    """Write project-level summary CSV with aggregated statistics."""
    summary_columns = [
        "repo_url",
        "repo_name",
        "branch",
        "tag",
        "commit_hash",
        "analysis_date",
        "total_files",
        "total_classes",
        "total_functions",
        # Aggregated metrics
        "avg_loc",
        "avg_sloc",
        "avg_lloc",
        "avg_cc_mean",
        "max_cc_max",
        "avg_mi_score",
        "avg_halstead_volume",
        "avg_halstead_effort",
        "avg_pylint_score",
        "total_pylint_errors",
        "avg_ruff_issues",
        "total_ruff_issues",
        "total_bandit_issues",
        "total_bandit_high",
        "avg_fan_in",
        "avg_fan_out",
        "declared_dependencies",
        "dependency_manifest",
        "dependency_audit_status",
        "dependency_vuln_count",
        "maintainability_score",
        "avg_wmc",
        "avg_dit",
        "avg_cbo",
        "avg_rfc",
        "avg_lcom",
    ]

    # Compute aggregates
    def _safe_avg(values):
        filtered = [v for v in values if v is not None]
        return round(sum(filtered) / len(filtered), 2) if filtered else 0.0

    def _safe_max(values):
        filtered = [v for v in values if v is not None]
        return max(filtered) if filtered else 0

    def _safe_sum(values):
        filtered = [v for v in values if v is not None]
        return sum(filtered)

    total_files = len(file_metrics)

    row = {
        **common_data,
        "total_files": total_files,
        "total_classes": len(class_metrics),
        "total_functions": len(func_metrics),
        "avg_loc": _safe_avg([f.loc for f in file_metrics]),
        "avg_sloc": _safe_avg([f.sloc for f in file_metrics]),
        "avg_lloc": _safe_avg([f.lloc for f in file_metrics]),
        "avg_cc_mean": _safe_avg([f.cc_mean for f in file_metrics]),
        "max_cc_max": _safe_max([f.cc_max for f in file_metrics]),
        "avg_mi_score": _safe_avg([f.mi_score for f in file_metrics]),
        "avg_halstead_volume": _safe_avg([f.volume for f in file_metrics]),
        "avg_halstead_effort": _safe_avg([f.effort for f in file_metrics]),
        "avg_pylint_score": _safe_avg([f.pylint_score for f in file_metrics]),
        "total_pylint_errors": _safe_sum([f.pylint_errors for f in file_metrics]),
        "avg_ruff_issues": _safe_avg([f.ruff_issues for f in file_metrics]),
        "total_ruff_issues": _safe_sum([f.ruff_issues for f in file_metrics]),
        "total_bandit_issues": _safe_sum([f.bandit_issues for f in file_metrics]),
        "total_bandit_high": _safe_sum([f.bandit_high for f in file_metrics]),
        "avg_fan_in": _safe_avg([f.fan_in for f in file_metrics]),
        "avg_fan_out": _safe_avg([f.fan_out for f in file_metrics]),
        "declared_dependencies": analysis.declared_dependencies
        if analysis.declared_dependencies is not None
        else "",
        "dependency_manifest": analysis.dependency_manifest or "",
        "dependency_audit_status": analysis.dependency_audit_status or "",
        "dependency_vuln_count": analysis.dependency_vuln_count
        if analysis.dependency_vuln_count is not None
        else "",
        "maintainability_score": analysis.maintainability_score
        if analysis.maintainability_score is not None
        else "",
        "avg_wmc": _safe_avg([c.wmc for c in class_metrics]),
        "avg_dit": _safe_avg([c.dit for c in class_metrics]),
        "avg_cbo": _safe_avg([c.cbo for c in class_metrics]),
        "avg_rfc": _safe_avg([c.rfc for c in class_metrics]),
        "avg_lcom": _safe_avg([c.lcom for c in class_metrics]),
    }

    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=summary_columns)
        writer.writeheader()
        writer.writerow(row)
