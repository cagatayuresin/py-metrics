# Data dictionary

PyMetrics exports four tables.

## Common columns

| Column | Meaning |
| --- | --- |
| `repo_url` | Analyzed GitHub repository URL |
| `repo_name` | Repository name parsed from the URL |
| `branch` | Branch or ref requested for the snapshot |
| `tag` | Optional analysis label |
| `commit_hash` | Snapshot commit that was analyzed |
| `analysis_date` | UTC analysis timestamp |
| `granularity` | `file`, `class`, or `function` |
| `relative_path` | Path relative to the repository root |

## File table

Includes size, cyclomatic complexity, maintainability index, Halstead,
Pylint, Ruff, Bandit, and import metrics. See
[`docs/metrics.md`](../docs/metrics.md) for formulas and interpretation.

Notable columns added for quality analysis:

| Column | Meaning |
| --- | --- |
| `ruff_issues`, `ruff_errors`, `ruff_warnings` | Ruff findings |
| `bandit_issues`, `bandit_high`, `bandit_medium`, `bandit_low` | Bandit severity counts |
| `fan_in` | Number of analyzed files that import this module |
| `fan_out` | Distinct modules imported by the file |

## Class table

CK / OO metrics plus class-level complexity aggregates.

## Function table

Per-function cyclomatic complexity and Halstead metrics.

## Summary table

One row per repository, including averages and the project-level fields
`declared_dependencies`, `dependency_manifest`, `dependency_audit_status`,
`dependency_vuln_count`, `total_ruff_issues`, `total_bandit_high`, and
`maintainability_score`.
