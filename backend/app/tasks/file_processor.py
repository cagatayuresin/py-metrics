import logging
import os

from app.services import (
    ast_service,
    bandit_service,
    dependency_service,
    pylint_service,
    radon_service,
    ruff_service,
)

logger = logging.getLogger(__name__)


def process_file_metrics(filepath: str, repo_path: str, registry_dict: dict) -> dict:
    """
    Multiprocessing worker function that isolates file parsing from DB operations.
    Extracts all raw, cyclomatic, OO, Halstead, Pylint, and Dependency metrics for a single file.
    Returns pure python dictionaries.
    """
    rel_path = os.path.relpath(filepath, repo_path).replace("\\", "/")

    try:
        with open(filepath, encoding="utf-8", errors="replace") as f:
            source = f.read()
    except Exception as e:
        return {"error": f"Read error: {str(e)}", "rel_path": rel_path}

    try:
        # File level
        raw = radon_service.extract_raw_metrics(source)
        cc = radon_service.extract_cc_metrics(source)
        mi = radon_service.extract_mi_metrics(source)
        hal = radon_service.extract_halstead_metrics(source)
        pyl = pylint_service.extract_pylint_metrics(filepath)
        dep = dependency_service.extract_dependency_metrics(source, filepath, repo_path)
        ruff = ruff_service.extract_ruff_metrics(filepath)
        bandit = bandit_service.extract_bandit_metrics(filepath)

        file_metric = {
            "file_path": filepath,
            "relative_path": rel_path,
            "raw": raw,
            "cc": cc,
            "mi": mi,
            "hal": hal,
            "pyl": pyl,
            "dep": dep,
            "ruff": ruff,
            "bandit": bandit,
        }

        # We must reconstruct the registry object dummy wrapper for compatibility with AST service
        class DummyRegistry:
            def __init__(self, c, children):
                self.classes = c
                self.children = children

        reg_obj = DummyRegistry(registry_dict.get("classes", {}), registry_dict.get("children", {}))

        # Class level
        class_metrics = []
        classes_in_file = ast_service.get_classes_in_file(filepath, reg_obj)
        cc_functions = radon_service.extract_cc_for_functions(source)
        cc_method_map = {f["function_name"]: f["cc"] for f in cc_functions}

        for class_name in classes_in_file:
            oo = ast_service.compute_class_metrics(class_name, reg_obj, cc_method_map)
            if oo:
                oo["file_path"] = filepath
                oo["relative_path"] = rel_path
                class_metrics.append(oo)

        # Function level
        function_metrics = []
        hal_per_func = radon_service.extract_halstead_per_function(source)

        for func_info in cc_functions:
            func_data = {
                "file_path": filepath,
                "relative_path": rel_path,
                "class_name": func_info.get("class_name"),
                "function_name": func_info["function_name"],
                "start_line": func_info.get("start_line"),
                "end_line": func_info.get("end_line"),
                "cc": func_info["cc"],
                "cc_rank": func_info["cc_rank"],
            }
            func_hal = hal_per_func.get(func_info["function_name"])
            if func_hal:
                func_data.update(func_hal)
            function_metrics.append(func_data)

        # Bugfix for 0 functions: if radon failed to parse specific methods but AST worked,
        # we can optionally fall back, but let's stick to this for now.

        return {
            "rel_path": rel_path,
            "error": None,
            "file_metric": file_metric,
            "class_metrics": class_metrics,
            "function_metrics": function_metrics,
        }
    except Exception as e:
        return {"error": f"Extraction error: {str(e)}", "rel_path": rel_path}
