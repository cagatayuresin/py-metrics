"""
Dependency / coupling metrics extraction via AST analysis.
Classifies imports as stdlib, third-party, or internal.
"""
import ast
import sys
import os
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# Python stdlib module names (3.10+)
try:
    STDLIB_MODULES = sys.stdlib_module_names
except AttributeError:
    # Fallback for Python < 3.10
    import pkgutil
    STDLIB_MODULES = {m.name for m in pkgutil.iter_modules() if m.module_finder is not None}
    # Add common ones
    STDLIB_MODULES |= {
        "os", "sys", "re", "json", "math", "datetime", "collections",
        "itertools", "functools", "pathlib", "typing", "abc", "io",
        "string", "textwrap", "unicodedata", "struct", "codecs",
        "logging", "warnings", "contextlib", "copy", "pprint",
        "enum", "dataclasses", "types", "inspect", "dis", "traceback",
        "unittest", "doctest", "argparse", "optparse", "configparser",
        "hashlib", "hmac", "secrets", "csv", "sqlite3", "xml",
        "html", "urllib", "http", "email", "socket", "ssl",
        "subprocess", "threading", "multiprocessing", "concurrent",
        "asyncio", "signal", "mmap", "ctypes", "tempfile", "shutil",
        "glob", "fnmatch", "stat", "fileinput", "pickle", "shelve",
        "marshal", "dbm", "gzip", "bz2", "zipfile", "tarfile",
        "zlib", "lzma", "queue", "heapq", "bisect", "array",
        "_thread", "time", "sched", "calendar", "locale", "gettext",
        "platform", "errno", "token", "tokenize", "ast", "compileall",
        "pdb", "cProfile", "profile", "timeit", "webbrowser", "test",
    }


def extract_dependency_metrics(
    source_code: str,
    file_path: str,
    project_root: str,
) -> Optional[dict]:
    """
    Extract dependency metrics by analyzing import statements.
    Classifies imports as stdlib, third_party, or internal.
    """
    try:
        tree = ast.parse(source_code)
    except SyntaxError:
        return None

    try:
        # Get list of project-internal module names
        project_modules = _get_project_modules(project_root)

        imports_count = 0
        stdlib = 0
        third_party = 0
        internal = 0
        modules_used = set()

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports_count += 1
                    module_name = alias.name.split(".")[0]
                    modules_used.add(module_name)
                    category = _classify_import(module_name, project_modules)
                    if category == "stdlib":
                        stdlib += 1
                    elif category == "internal":
                        internal += 1
                    else:
                        third_party += 1

            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    imports_count += 1
                    module_name = node.module.split(".")[0]
                    modules_used.add(module_name)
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
        }

    except Exception as e:
        logger.warning(f"Dependency metrics failed for {file_path}: {e}")
        return None


def _classify_import(module_name: str, project_modules: set) -> str:
    """Classify an import as stdlib, internal, or third_party."""
    if module_name in STDLIB_MODULES:
        return "stdlib"
    elif module_name in project_modules:
        return "internal"
    else:
        return "third_party"


def _get_project_modules(project_root: str) -> set:
    """Get set of module names that belong to the project."""
    modules = set()
    for root, dirs, files in os.walk(project_root):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d != "__pycache__"]
        rel = os.path.relpath(root, project_root)

        # If this directory has __init__.py, it's a package
        if "__init__.py" in files or rel == ".":
            if rel != ".":
                module_name = rel.replace(os.sep, ".").split(".")[0]
                modules.add(module_name)

        # Individual .py files at top level
        if rel == ".":
            for f in files:
                if f.endswith(".py") and f != "__init__.py":
                    modules.add(f[:-3])

    return modules
