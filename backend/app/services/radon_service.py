"""
Radon-based metrics extraction service.
Extracts raw, cyclomatic complexity, maintainability index, and Halstead metrics.
"""
import logging
from typing import Optional

from radon.raw import analyze
from radon.complexity import cc_visit, cc_rank as get_cc_rank
from radon.metrics import mi_visit, h_visit

logger = logging.getLogger(__name__)


def extract_raw_metrics(source_code: str) -> Optional[dict]:
    """Extract raw/size metrics using radon.raw.analyze."""
    try:
        result = analyze(source_code)
        loc = result.loc if result.loc else 1
        return {
            "loc": result.loc,
            "sloc": result.sloc,
            "lloc": result.lloc,
            "cloc": result.comments,
            "blank": result.blank,
            "comments_ratio": round(result.comments / loc, 4) if loc > 0 else 0.0,
        }
    except Exception as e:
        logger.warning(f"Raw metrics extraction failed: {e}")
        return None


def extract_cc_metrics(source_code: str) -> Optional[dict]:
    """Extract cyclomatic complexity metrics using radon.complexity.cc_visit."""
    try:
        blocks = cc_visit(source_code)

        if not blocks:
            return {
                "cc_mean": 0.0,
                "cc_max": 0,
                "cc_min": 0,
                "cc_sum": 0,
                "cc_rank": "A",
                "num_functions": 0,
                "num_classes": 0,
                "num_methods": 0,
            }

        num_functions = 0
        num_classes = 0
        num_methods = 0
        all_cc = []

        for block in blocks:
            btype = type(block).__name__
            if btype in ("Function", "Method"):
                if getattr(block, "is_method", False) or btype == "Method":
                    num_methods += 1
                else:
                    num_functions += 1
                all_cc.append(block.complexity)
            elif btype == "Class":
                num_classes += 1
                if hasattr(block, "methods"):
                    for method in block.methods:
                        num_methods += 1
                        all_cc.append(method.complexity)

        if not all_cc:
            all_cc = [1]

        cc_sum = sum(all_cc)
        cc_mean = cc_sum / len(all_cc)

        return {
            "cc_mean": round(cc_mean, 2),
            "cc_max": max(all_cc),
            "cc_min": min(all_cc),
            "cc_sum": cc_sum,
            "cc_rank": get_cc_rank(cc_mean),
            "num_functions": num_functions,
            "num_classes": num_classes,
            "num_methods": num_methods,
        }
    except Exception as e:
        logger.warning(f"CC metrics extraction failed: {e}")
        return None


def extract_cc_for_functions(source_code: str) -> list[dict]:
    """Extract per-function/method CC values for function-level metrics."""
    results = []
    try:
        blocks = cc_visit(source_code)
        
        def _add_block(block):
            btype = type(block).__name__
            if btype in ("Function", "Method"):
                results.append({
                    "function_name": getattr(block, "name", "unknown"),
                    "class_name": getattr(block, "classname", None),
                    "start_line": getattr(block, "lineno", 0),
                    "end_line": getattr(block, "endline", 0),
                    "cc": getattr(block, "complexity", 0),
                    "cc_rank": get_cc_rank(getattr(block, "complexity", 0))
                })
            elif btype == "Class":
                for m in getattr(block, "methods", []):
                    _add_block(m)
                    
        for block in blocks:
            _add_block(block)

        return results
    except Exception as e:
        logger.warning(f"Per-function CC extraction failed: {e}")
    return results


def extract_mi_metrics(source_code: str) -> Optional[dict]:
    """Extract maintainability index using radon.metrics.mi_visit."""
    try:
        mi_score = mi_visit(source_code, multi=True)
        # Determine rank
        if mi_score >= 20:
            mi_rank = "A"
        elif mi_score >= 10:
            mi_rank = "B"
        else:
            mi_rank = "C"

        return {
            "mi_score": round(mi_score, 2),
            "mi_rank": mi_rank,
        }
    except Exception as e:
        logger.warning(f"MI metrics extraction failed: {e}")
        return None


def extract_halstead_metrics(source_code: str) -> Optional[dict]:
    """Extract Halstead complexity metrics using radon.metrics.h_visit."""
    try:
        result = h_visit(source_code)

        # h_visit returns a HalsteadReport with total and per-function data
        total = result.total if hasattr(result, "total") else result

        if not total or (hasattr(total, "h1") and total.h1 == 0):
            return None

        return {
            "h1": total.h1,
            "h2": total.h2,
            "n1": total.N1,
            "n2": total.N2,
            "vocabulary": total.h1 + total.h2,
            "length": total.N1 + total.N2,
            "calculated_length": round(total.calculated_length, 4) if total.calculated_length else None,
            "volume": round(total.volume, 4) if total.volume else None,
            "difficulty": round(total.difficulty, 4) if total.difficulty else None,
            "effort": round(total.effort, 4) if total.effort else None,
            "time": round(total.time, 4) if total.time else None,
            "bugs_halstead": round(total.bugs, 6) if total.bugs else None,
        }
    except Exception as e:
        logger.warning(f"Halstead metrics extraction failed: {e}")
        return None


def extract_halstead_per_function(source_code: str) -> dict[str, dict]:
    """Extract Halstead metrics per function. Returns dict keyed by function name."""
    results = {}
    try:
        report = h_visit(source_code)
        if hasattr(report, "functions") and report.functions:
            for func_report in report.functions:
                if func_report and hasattr(func_report, "h1"):
                    name = getattr(func_report, "name", None)
                    if not name:
                        continue
                    results[name] = {
                        "h1": func_report.h1,
                        "h2": func_report.h2,
                        "n1": func_report.N1,
                        "n2": func_report.N2,
                        "vocabulary": func_report.h1 + func_report.h2,
                        "length": func_report.N1 + func_report.N2,
                        "calculated_length": round(func_report.calculated_length, 4) if func_report.calculated_length else None,
                        "volume": round(func_report.volume, 4) if func_report.volume else None,
                        "difficulty": round(func_report.difficulty, 4) if func_report.difficulty else None,
                        "effort": round(func_report.effort, 4) if func_report.effort else None,
                        "time": round(func_report.time, 4) if func_report.time else None,
                        "bugs_halstead": round(func_report.bugs, 6) if func_report.bugs else None,
                    }
    except Exception as e:
        logger.warning(f"Per-function Halstead extraction failed: {e}")
    return results
