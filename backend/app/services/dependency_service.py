"""
Dependency / coupling metrics extraction via AST analysis.
Classifies imports as stdlib, third-party, or internal.
"""

from __future__ import annotations

import ast
import logging
import os
import sys

logger = logging.getLogger(__name__)

try:
    STDLIB_MODULES = sys.stdlib_module_names
except AttributeError:
    import pkgutil

    STDLIB_MODULES = {m.name for m in pkgutil.iter_modules() if m.module_finder is not None}

_PROJECT_MODULE_CACHE: dict[str, set[str]] = {}


def module_name_from_path(relative_path: str) -> str:
    """Convert a repo-relative Python path to a dotted module name."""
    rel = relative_path.replace("\\", "/")
    if rel.endswith("/__init__.py"):
        rel = rel[: -len("/__init__.py")]
    elif rel.endswith(".py"):
        rel = rel[:-3]
    if rel.startswith("src/"):
        rel = rel[4:]
    return rel.replace("/", ".")


def extract_dependency_metrics(
    source_code: str,
    file_path: str,
    project_root: str,
) -> dict | None:
    """
    Extract dependency metrics by analyzing import statements.
    Classifies imports as stdlib, third_party, or internal.
    """
    try:
        tree = ast.parse(source_code)
    except SyntaxError:
        return None

    try:
        project_modules = _get_project_modules(project_root)

        imports_count = 0
        stdlib = 0
        third_party = 0
        internal = 0
        modules_used: set[str] = set()
        imported_modules: list[str] = []

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports_count += 1
                    module_name = alias.name.split(".")[0]
                    modules_used.add(module_name)
                    imported_modules.append(alias.name)
                    category = _classify_import(module_name, project_modules)
                    if category == "stdlib":
                        stdlib += 1
                    elif category == "internal":
                        internal += 1
                    else:
                        third_party += 1

            elif isinstance(node, ast.ImportFrom):
                imports_count += 1
                if node.level and node.level > 0:
                    internal += 1
                    module_name = node.module.split(".")[0] if node.module else "."
                    modules_used.add(module_name)
                    imported_modules.append(node.module or ".")
                    continue
                if node.module:
                    module_name = node.module.split(".")[0]
                    modules_used.add(module_name)
                    imported_modules.append(node.module)
                    category = _classify_import(module_name, project_modules)
                    if category == "stdlib":
                        stdlib += 1
                    elif category == "internal":
                        internal += 1
                    else:
                        third_party += 1

        return {
            "imports_count": imports_count,
            "stdlib_imports": stdlib,
            "third_party_imports": third_party,
            "internal_imports": internal,
            "fan_out": len(modules_used),
            "imported_modules": imported_modules,
        }

    except Exception as e:
        logger.warning("Dependency metrics failed for %s: %s", file_path, e)
        return None


def compute_fan_in(file_imports: dict[str, list[str]]) -> dict[str, int]:
    """Count how many analyzed files import each internal module path."""
    module_to_path = {module_name_from_path(path): path for path in file_imports}
    counts = {path: 0 for path in file_imports}

    for source_path, imports in file_imports.items():
        source_module = module_name_from_path(source_path)
        seen_targets: set[str] = set()
        for imported in imports:
            target = imported
            while target:
                mapped = module_to_path.get(target)
                if mapped and mapped != source_path and mapped not in seen_targets:
                    counts[mapped] += 1
                    seen_targets.add(mapped)
                    break
                if "." not in target:
                    break
                target = target.rsplit(".", 1)[0]
            # Also match top-level package imports such as ``import flask``.
            top = imported.split(".")[0]
            mapped = module_to_path.get(top)
            if mapped and mapped != source_path and mapped not in seen_targets:
                counts[mapped] += 1
                seen_targets.add(mapped)
        _ = source_module
    return counts


def clear_project_module_cache() -> None:
    _PROJECT_MODULE_CACHE.clear()


def _classify_import(module_name: str, project_modules: set) -> str:
    if module_name in STDLIB_MODULES:
        return "stdlib"
    if module_name in project_modules:
        return "internal"
    return "third_party"


def _get_project_modules(project_root: str) -> set:
    cached = _PROJECT_MODULE_CACHE.get(project_root)
    if cached is not None:
        return cached

    modules: set[str] = set()
    for root, dirs, files in os.walk(project_root):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d != "__pycache__"]
        rel = os.path.relpath(root, project_root)

        if ("__init__.py" in files or rel == ".") and rel != ".":
            module_name = rel.replace(os.sep, ".").split(".")[0]
            if module_name == "src":
                continue
            modules.add(module_name)

        if rel in {".", "src"}:
            for f in files:
                if f.endswith(".py") and f != "__init__.py":
                    modules.add(f[:-3])
            if rel == "src":
                for dirname in dirs:
                    modules.add(dirname)

    _PROJECT_MODULE_CACHE[project_root] = modules
    return modules
