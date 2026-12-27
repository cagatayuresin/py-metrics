# Metrics Reference

PyMetrics exports four CSV-ready tables: file, class, function, and summary. The UI uses the same metric dictionary as this page: every `i` icon in the dashboard opens the detailed reference view in a new tab and highlights the selected metric.

For the dataset release contract, see [`dataset/schema.json`](https://github.com/cagatayuresin/py-metrics/blob/main/dataset/schema.json) and [`dataset/DATA_DICTIONARY.md`](https://github.com/cagatayuresin/py-metrics/blob/main/dataset/DATA_DICTIONARY.md).

## How to read metrics

Metrics are signals, not verdicts. A high value should usually answer "where should I look first?" rather than "this code is bad." The most useful readings combine families:

- **Size + complexity:** large files with high `cc_max` are usually more review-heavy than large data/config modules.
- **Complexity + comments:** complex modules with low `comments_ratio` may need explanation before refactoring.
- **CK + lint:** classes with high `wmc`, `cbo`, or `lcom` and weak Pylint or Bandit results are strong review candidates.
- **Pylint + structural metrics:** lint errors tell a different story than maintainability scores; together they separate style issues from risky logic.

## File-Level Metrics

| Group | Columns | Source | What it helps with |
| --- | --- | --- | --- |
| Size / raw | `loc`, `sloc`, `lloc`, `cloc`, `blank`, `comments_ratio` | Radon raw | Baseline scale, documentation density, normalization. |
| Cyclomatic complexity | `cc_mean`, `cc_max`, `cc_min`, `cc_sum`, `cc_rank`, `num_functions`, `num_classes`, `num_methods` | Radon CC | Branching/test effort and risky functions/files. |
| Maintainability | `mi_score`, `mi_rank` | Radon MI | High-level maintainability triage; higher is better. |
| Halstead | `h1`, `h2`, `n1`, `n2`, `vocabulary`, `length`, `calculated_length`, `volume`, `difficulty`, `effort`, `time`, `bugs_halstead` | Radon Halstead | Cognitive-load and information-content signals. |
| Pylint | `pylint_score`, `pylint_errors`, `pylint_warnings`, `pylint_conventions`, `pylint_refactors` | Pylint | Lint quality, likely mistakes, style/refactor suggestions. |
| Ruff | `ruff_issues`, `ruff_errors`, `ruff_warnings` | Ruff | Fast lint findings and error-like (`E`/`F`) counts. |
| Bandit | `bandit_issues`, `bandit_high`, `bandit_medium`, `bandit_low` | Bandit | Security findings by severity. |
| Imports | `imports_count`, `stdlib_imports`, `third_party_imports`, `internal_imports`, `fan_out`, `fan_in` | Custom AST import classifier | Dependency footprint and coupling surface. |

## Cyclomatic Complexity

Thomas McCabe introduced cyclomatic complexity in 1976 as a graph-theoretic count of independent paths through a program. In practice, `cc` rises when code adds branches: `if`, `for`, `while`, exception handlers, boolean decision points, and similar control-flow constructs.

- `cc` is per function/method.
- `cc_mean`, `cc_max`, `cc_min`, `cc_sum` aggregate function/method complexity at file or class level.
- `cc_rank` is Radon's A-F grade.

Use it to estimate test effort and review risk. A single function with very high `cc` deserves attention even when file-level averages look fine.

References: [McCabe 1976](https://doi.org/10.1109/TSE.1976.233837), [Radon documentation](https://radon.readthedocs.io/en/latest/intro.html).

## Maintainability Index

Maintainability Index combines size, cyclomatic complexity, Halstead volume, and comment signal into a composite score. It is useful as a dashboard KPI because it compresses several dimensions into one number, but it should not replace the underlying metrics.

- `mi_score`: maintainability score, typically read as higher is better.
- `mi_rank`: coarse grade derived from the score (`A` ≥ 20, `B` ≥ 10, otherwise `C`).

Use it as a triage entry point, then inspect `cc_*`, `volume`, `loc`, and comments to understand why a file scored poorly.

References: [Maintainability Index overview](https://learn.microsoft.com/en-us/visualstudio/code-quality/code-metrics-maintainability-index-range-and-meaning?view=vs-2022), [Radon documentation](https://radon.readthedocs.io/en/latest/intro.html).

## Halstead Software Science

Maurice Halstead proposed software-science measures in 1977. The model treats programs as operators and operands, then derives vocabulary, length, volume, difficulty, effort, time, and estimated bugs. PyMetrics keeps the full family because it is common in empirical software engineering datasets.

| Column | Meaning |
| --- | --- |
| `h1`, `h2` | Distinct operators and operands. |
| `n1`, `n2` | Total operator and operand occurrences. |
| `vocabulary` | `h1 + h2`. |
| `length` | `n1 + n2`. |
| `calculated_length` | Theoretical program length from vocabulary. |
| `volume` | Information content of the implementation. |
| `difficulty` | Estimated difficulty from operator/operand diversity and reuse. |
| `effort` | `volume * difficulty`, a relative cognitive-effort signal. |
| `time` | Historical effort-to-time conversion. |
| `bugs_halstead` | Formula-based bug estimate; **not** a real defect label. |

Use Halstead metrics comparatively within the same toolchain. They are useful dataset features, but the historical `time` and `bugs_halstead` formulas should be treated as relative signals.

References: [Halstead 1977](https://dl.acm.org/doi/book/10.5555/540137), [Radon documentation](https://radon.readthedocs.io/en/latest/intro.html).

## Class-Level CK Metrics

The Chidamber-Kemerer metric suite became a standard object-oriented metric family in the 1990s. PyMetrics adapts these metrics to Python with an AST walker and project-local class registry.

| Column | Meaning | Typical use |
| --- | --- | --- |
| `wmc` | Weighted Methods per Class: sum of method complexity. | Large or hard-to-test class detection. |
| `dit` | Depth of Inheritance Tree. | Hidden behavior / inheritance risk. |
| `noc` | Number of immediate children. | Base-class influence and change ripple. |
| `cbo` | Coupling Between Objects: distinct project classes referenced. | Coupling hotspots. |
| `rfc` | Response For a Class: own methods plus invoked methods. | Behavioral surface area. |
| `lcom` | Lack of Cohesion of Methods. | Split-class candidates. |
| `nom`, `nof`, `nosf`, `nosm` | Method, instance-field, static-field, and static-method counts. | Class shape and statefulness. |
| `norm` | Number of overridden methods. | Inheritance behavior review. |
| `noc_methods` | Public method count. | API surface. |
| `loc_class` | Source span of the class definition. | Class size context. |

Reference: [Chidamber & Kemerer 1994](https://doi.org/10.1109/32.295895).

## Pylint, Ruff, Bandit, and Dependency Metrics

Pylint and Ruff capture lint quality. Bandit records security findings. Dependency metrics come from Python's AST and classify imports as standard library, third-party, or internal.

| Column | Meaning |
| --- | --- |
| `pylint_score` | Pylint aggregate score from 0 to 10. |
| `pylint_errors`, `pylint_warnings`, `pylint_conventions`, `pylint_refactors` | Pylint message counts by category. |
| `ruff_issues`, `ruff_errors`, `ruff_warnings` | Ruff finding counts. |
| `bandit_issues`, `bandit_high`, `bandit_medium`, `bandit_low` | Bandit severity counts. |
| `imports_count` | Total imports discovered in a file. |
| `stdlib_imports`, `third_party_imports`, `internal_imports` | Import classification. |
| `fan_out` | Number of distinct imported modules. |
| `fan_in` | Number of analyzed files that import this module. |

Use lint, security, and dependency metrics as context: high `fan_out` can mean orchestration code, integration code, or excessive coupling, and the difference matters.

References: [Pylint documentation](https://pylint.readthedocs.io/), [Ruff documentation](https://docs.astral.sh/ruff/), [Bandit documentation](https://bandit.readthedocs.io/), [Python `ast` module](https://docs.python.org/3/library/ast.html).

## Summary Metrics

The summary endpoint and `metrics_summary.csv` provide repo-level aggregates:

- Counts: `total_files`, `total_classes`, `total_functions`
- Size and complexity averages: `avg_loc`, `avg_sloc`, `avg_lloc`, `avg_cc_mean`, `max_cc_max`, `avg_mi_score`
- Halstead / Pylint aggregates: `avg_halstead_volume`, `avg_halstead_effort`, `avg_pylint_score`, `total_pylint_errors`
- Quality aggregates: `avg_ruff_issues`, `total_ruff_issues`, `total_bandit_issues`, `total_bandit_high`, `maintainability_score`
- Dependency aggregates: `avg_fan_in`, `avg_fan_out`, `declared_dependencies`, `dependency_manifest`, `dependency_audit_status`, `dependency_vuln_count`
- Class aggregates: `avg_wmc`, `avg_dit`, `avg_cbo`, `avg_rfc`, `avg_lcom`

## Operational Trade-Offs

- `CLONE_SHALLOW=true` is the default. The analyzer fetches a snapshot, including pinned commit SHAs.
- `PYLINT_ENABLED=false`, `RUFF_ENABLED=false`, and `BANDIT_ENABLED=false` skip those scanners independently.
- `PIP_AUDIT_ENABLED=false` is the default because vulnerability lookup needs network access. Declared dependency counts are still recorded when a manifest exists.
- `SKIP_TEST_FILES=true` excludes test files from research tables. Set it to `false` when comparing product code and test suites together.
- `MAX_REPO_SIZE_MB`, `MAX_FILE_COUNT`, `ANALYSIS_TIMEOUT_SEC`, and the per-tool timeouts are the main performance and safety controls.
