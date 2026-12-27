"""
Custom AST-based Object-Oriented metrics extractor.
Two-pass walker for computing CK metrics suite at class level.
"""

import ast
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)


class ClassInfo:
    """Holds information about a single class gathered during Pass 1."""

    def __init__(self, name: str, file_path: str, node: ast.ClassDef):
        self.name = name
        self.file_path = file_path
        self.node = node
        self.base_names: list[str] = [self._get_base_name(b) for b in node.bases]
        self.methods: list[ast.FunctionDef] = []
        self.static_methods: list[str] = []
        self.instance_fields: set[str] = set()
        self.static_fields: set[str] = set()
        self.lineno = node.lineno
        self.end_lineno = node.end_lineno or node.lineno

        self._extract_members(node)

    @staticmethod
    def _get_base_name(base_node) -> str:
        if isinstance(base_node, ast.Name):
            return base_node.id
        elif isinstance(base_node, ast.Attribute):
            return base_node.attr
        return ""

    def _extract_members(self, node: ast.ClassDef):
        for item in ast.walk(node):
            # Instance fields: self.xxx in __init__
            if isinstance(item, ast.Assign):
                for target in item.targets:
                    if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name):
                        if target.value.id == "self":
                            self.instance_fields.add(target.attr)
                        elif (
                            target.value.id == node.name
                            or isinstance(target.value, ast.Name)
                            and target.value.id != "self"
                        ):
                            pass  # could be class-level, handled below

        # Direct children
        for item in node.body:
            if isinstance(item, ast.FunctionDef | ast.AsyncFunctionDef):
                self.methods.append(item)
                # Check for @staticmethod
                for decorator in item.decorator_list:
                    if isinstance(decorator, ast.Name) and decorator.id == "staticmethod":
                        self.static_methods.append(item.name)
            elif isinstance(item, ast.Assign):
                # Static fields (class-level assignments)
                for target in item.targets:
                    if isinstance(target, ast.Name):
                        self.static_fields.add(target.id)
            elif isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
                self.static_fields.add(item.target.id)

        # Re-extract instance fields specifically from methods
        self.instance_fields = set()
        for method in self.methods:
            for child in ast.walk(method):
                if (
                    isinstance(child, ast.Attribute)
                    and isinstance(child.value, ast.Name)
                    and child.value.id == "self"
                ):
                    self.instance_fields.add(child.attr)


class ProjectClassRegistry:
    """
    Pass 1: Build project-wide class registry.
    Maps class names to ClassInfo, tracks inheritance.
    """

    def __init__(self):
        self.classes: dict[str, ClassInfo] = {}
        self.children: dict[str, list[str]] = defaultdict(list)
        self.parent_map: dict[str, list[str]] = {}

    def register_file(self, file_path: str, source_code: str):
        """Parse a single file and register all classes."""
        try:
            tree = ast.parse(source_code)
        except SyntaxError:
            return

        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                info = ClassInfo(node.name, file_path, node)
                self.classes[node.name] = info
                self.parent_map[node.name] = info.base_names

    def build_children_map(self):
        """After all files are registered, build the children mapping."""
        for cls_name, bases in self.parent_map.items():
            for base in bases:
                if base in self.classes:
                    self.children[base].append(cls_name)


def _compute_dit(class_name: str, registry: ProjectClassRegistry, visited: set = None) -> int:
    """Compute Depth of Inheritance Tree recursively."""
    if visited is None:
        visited = set()
    if class_name in visited:
        return 0
    visited.add(class_name)

    info = registry.classes.get(class_name)
    if not info or not info.base_names:
        return 0

    max_depth = 0
    for base in info.base_names:
        if base in registry.classes:
            depth = 1 + _compute_dit(base, registry, visited.copy())
            max_depth = max(max_depth, depth)
        elif base not in ("object", "Exception", "BaseException"):
            max_depth = max(max_depth, 1)

    return max_depth


def _compute_cbo(class_info: ClassInfo, registry: ProjectClassRegistry) -> int:
    """Compute Coupling Between Objects — distinct classes referenced."""
    referenced_classes = set()
    known_names = set(registry.classes.keys())

    for method in class_info.methods:
        for node in ast.walk(method):
            # Direct class references: ClassName()
            if isinstance(node, ast.Name) and node.id in known_names and node.id != class_info.name:
                referenced_classes.add(node.id)
            # Attribute access: module.ClassName
            elif (
                isinstance(node, ast.Attribute)
                and isinstance(node.value, ast.Name)
                and node.attr in known_names
                and node.attr != class_info.name
            ):
                referenced_classes.add(node.attr)

    return len(referenced_classes)


def _compute_rfc(class_info: ClassInfo, registry: ProjectClassRegistry) -> int:
    """Compute Response For a Class — own methods + distinct external calls."""
    own_method_names = {m.name for m in class_info.methods}
    external_calls = set()

    for method in class_info.methods:
        for node in ast.walk(method):
            if isinstance(node, ast.Call):
                func = node.func
                if isinstance(func, ast.Name) and func.id not in own_method_names:
                    external_calls.add(func.id)
                elif isinstance(func, ast.Attribute):
                    # self.method() calls are own; others are external
                    if isinstance(func.value, ast.Name) and func.value.id == "self":
                        continue
                    external_calls.add(func.attr)

    return len(own_method_names) + len(external_calls)


def _compute_lcom(class_info: ClassInfo) -> float:
    """
    Compute LCOM using Henderson-Sellers variant.
    LCOM = (1/|F|) * sum(mu(Aj)) - |M|) / (1 - |M|)
    where mu(Aj) = number of methods accessing field Aj
    Returns 0 if <= 1 method or 0 fields.
    """
    methods = class_info.methods
    fields = class_info.instance_fields

    m_count = len(methods)
    f_count = len(fields)

    if m_count <= 1 or f_count == 0:
        return 0.0

    # For each field, count how many methods access it
    field_method_count = {}
    for field in fields:
        count = 0
        for method in methods:
            for node in ast.walk(method):
                if (
                    isinstance(node, ast.Attribute)
                    and isinstance(node.value, ast.Name)
                    and node.value.id == "self"
                    and node.attr == field
                ):
                    count += 1
                    break
        field_method_count[field] = count

    sum_mu = sum(field_method_count.values())
    lcom = ((sum_mu / f_count) - m_count) / (1 - m_count)

    return round(max(0.0, lcom), 4)


def _compute_norm(class_info: ClassInfo, registry: ProjectClassRegistry) -> int:
    """Count overridden methods — same name exists in a parent class."""
    own_methods = {m.name for m in class_info.methods}
    overridden = 0

    def _get_parent_methods(cls_name: str, visited: set) -> set:
        if cls_name in visited:
            return set()
        visited.add(cls_name)
        parent_info = registry.classes.get(cls_name)
        if not parent_info:
            return set()
        parent_methods = {m.name for m in parent_info.methods}
        for base in parent_info.base_names:
            parent_methods |= _get_parent_methods(base, visited)
        return parent_methods

    for base in class_info.base_names:
        parent_methods = _get_parent_methods(base, set())
        overridden += len(own_methods & parent_methods)

    return overridden


def compute_class_metrics(
    class_name: str,
    registry: ProjectClassRegistry,
    cc_per_method: dict[str, int] = None,
) -> dict | None:
    """
    Pass 2: Compute all OO metrics for a single class.
    cc_per_method: dict mapping method_name -> CC value (from radon)
    """
    info = registry.classes.get(class_name)
    if not info:
        return None

    try:
        # WMC: sum of CC of all methods
        if cc_per_method is None:
            cc_per_method = {}
        cc_values = [cc_per_method.get(m.name, 1) for m in info.methods]
        wmc = sum(cc_values) if cc_values else 0

        # DIT
        dit = _compute_dit(class_name, registry)

        # NOC
        noc = len(registry.children.get(class_name, []))

        # CBO
        cbo = _compute_cbo(info, registry)

        # RFC
        rfc = _compute_rfc(info, registry)

        # LCOM
        lcom = _compute_lcom(info)

        # Simple counts
        nom = len(info.methods)
        nof = len(info.instance_fields)
        nosf = len(info.static_fields)
        nosm = len(info.static_methods)
        norm = _compute_norm(info, registry)
        noc_methods_val = len([m for m in info.methods if not m.name.startswith("_")])
        loc_class = info.end_lineno - info.lineno + 1

        # CC aggregates for the class
        cc_mean = round(sum(cc_values) / len(cc_values), 2) if cc_values else 0.0
        cc_max = max(cc_values) if cc_values else 0
        cc_sum_val = sum(cc_values) if cc_values else 0

        return {
            "class_name": class_name,
            "wmc": wmc,
            "dit": dit,
            "noc": noc,
            "cbo": cbo,
            "rfc": rfc,
            "lcom": lcom,
            "nom": nom,
            "nof": nof,
            "nosf": nosf,
            "nosm": nosm,
            "norm": norm,
            "noc_methods": noc_methods_val,
            "loc_class": loc_class,
            "cc_mean": cc_mean,
            "cc_max": cc_max,
            "cc_sum": cc_sum_val,
        }
    except Exception as e:
        logger.warning(f"OO metrics failed for class {class_name}: {e}")
        return None


def build_registry(file_sources: dict[str, str]) -> ProjectClassRegistry:
    """
    Build project-wide class registry from all source files.
    file_sources: dict mapping file_path -> source_code
    """
    registry = ProjectClassRegistry()
    for file_path, source_code in file_sources.items():
        registry.register_file(file_path, source_code)
    registry.build_children_map()
    return registry


def get_classes_in_file(file_path: str, registry: ProjectClassRegistry) -> list[str]:
    """Get list of class names defined in a specific file."""
    return [name for name, info in registry.classes.items() if info.file_path == file_path]
