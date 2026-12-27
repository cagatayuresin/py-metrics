"""Project-level maintainability roll-up from file metrics."""

from __future__ import annotations


def _avg(values: list[float | int | None]) -> float | None:
    filtered = [float(v) for v in values if v is not None]
    if not filtered:
        return None
    return sum(filtered) / len(filtered)


def compute_maintainability_score(file_rows: list[dict]) -> float | None:
    """Return a 0-100 project maintainability score.

    The score blends Radon MI, Pylint, Ruff issue density, and Bandit high
    findings. Missing families are ignored rather than treated as zero.
    """
    if not file_rows:
        return None

    avg_mi = _avg([row.get("mi_score") for row in file_rows])
    avg_pylint = _avg([row.get("pylint_score") for row in file_rows])
    total_sloc = sum(int(row.get("sloc") or 0) for row in file_rows)
    total_ruff = sum(
        int(row.get("ruff_issues") or 0) for row in file_rows if row.get("ruff_issues") is not None
    )
    total_bandit_high = sum(
        int(row.get("bandit_high") or 0) for row in file_rows if row.get("bandit_high") is not None
    )

    parts: list[tuple[float, float]] = []
    if avg_mi is not None:
        parts.append((0.5, max(0.0, min(100.0, avg_mi))))
    if avg_pylint is not None:
        parts.append((0.3, max(0.0, min(100.0, avg_pylint * 10.0))))
    if any(row.get("ruff_issues") is not None for row in file_rows):
        density = (total_ruff / total_sloc) * 1000.0 if total_sloc else float(total_ruff)
        parts.append((0.2, max(0.0, 100.0 - min(100.0, density))))

    if not parts:
        return None

    weight = sum(w for w, _ in parts)
    score = sum(w * value for w, value in parts) / weight
    score -= min(30.0, total_bandit_high * 5.0)
    return round(max(0.0, min(100.0, score)), 2)
