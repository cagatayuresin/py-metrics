"""
Unit tests for ast_service — OO/CK metrics extraction via AST analysis.
"""

from app.services.ast_service import (
    build_registry,
    compute_class_metrics,
    get_classes_in_file,
)

SIMPLE_CLASS = """\
class Animal:
    species_count = 0

    def __init__(self, name):
        self.name = name
        self.alive = True

    def speak(self):
        return "..."

    def get_name(self):
        return self.name
"""

INHERITANCE_SOURCE = """\
class Base:
    def method_a(self):
        return 1

    def method_b(self):
        return 2


class Child(Base):
    def method_b(self):
        return 3

    def method_c(self):
        return 4


class GrandChild(Child):
    def method_a(self):
        return 5
"""

COUPLED_CLASSES = """\
class Logger:
    def log(self, msg):
        print(msg)

class Service:
    def process(self):
        logger = Logger()
        logger.log("processing")
"""

MULTI_FILE_A = """\
class Parent:
    def do_work(self):
        pass
"""

MULTI_FILE_B = """\
class ChildA(Parent):
    pass

class ChildB(Parent):
    pass
"""


class TestBuildRegistry:
    def test_single_file(self):
        registry = build_registry({"a.py": SIMPLE_CLASS})
        assert "Animal" in registry.classes
        info = registry.classes["Animal"]
        assert len(info.methods) == 3  # __init__, speak, get_name
        assert "name" in info.instance_fields
        assert "alive" in info.instance_fields

    def test_inheritance_tracking(self):
        registry = build_registry({"a.py": INHERITANCE_SOURCE})
        assert "Base" in registry.classes
        assert "Child" in registry.classes
        assert "GrandChild" in registry.classes
        assert "Child" in registry.children["Base"]
        assert "GrandChild" in registry.children["Child"]

    def test_multi_file(self):
        registry = build_registry({"a.py": MULTI_FILE_A, "b.py": MULTI_FILE_B})
        assert "Parent" in registry.classes
        assert "ChildA" in registry.classes
        assert "ChildB" in registry.classes
        assert "ChildA" in registry.children["Parent"]
        assert "ChildB" in registry.children["Parent"]


class TestComputeClassMetrics:
    def test_basic_metrics(self):
        registry = build_registry({"a.py": SIMPLE_CLASS})
        result = compute_class_metrics("Animal", registry)
        assert result is not None
        assert result["class_name"] == "Animal"
        assert result["nom"] == 3  # __init__, speak, get_name
        assert result["nof"] >= 2  # name, alive
        assert result["dit"] == 0  # no inheritance
        assert result["noc"] == 0  # no children
        assert result["loc_class"] > 0
        assert result["nosf"] >= 1  # species_count

    def test_dit_computation(self):
        registry = build_registry({"a.py": INHERITANCE_SOURCE})
        base_result = compute_class_metrics("Base", registry)
        child_result = compute_class_metrics("Child", registry)
        grandchild_result = compute_class_metrics("GrandChild", registry)
        assert base_result["dit"] == 0
        assert child_result["dit"] == 1
        assert grandchild_result["dit"] == 2

    def test_noc_computation(self):
        registry = build_registry({"a.py": MULTI_FILE_A, "b.py": MULTI_FILE_B})
        result = compute_class_metrics("Parent", registry)
        assert result["noc"] == 2  # ChildA and ChildB

    def test_cbo_computation(self):
        registry = build_registry({"a.py": COUPLED_CLASSES})
        result = compute_class_metrics("Service", registry)
        assert result["cbo"] >= 1  # references Logger

    def test_norm_overridden_methods(self):
        registry = build_registry({"a.py": INHERITANCE_SOURCE})
        child_result = compute_class_metrics("Child", registry)
        assert child_result["norm"] >= 1  # overrides method_b

    def test_wmc_with_cc(self):
        registry = build_registry({"a.py": SIMPLE_CLASS})
        cc_map = {"__init__": 1, "speak": 1, "get_name": 1}
        result = compute_class_metrics("Animal", registry, cc_per_method=cc_map)
        assert result["wmc"] == 3

    def test_nonexistent_class(self):
        registry = build_registry({"a.py": SIMPLE_CLASS})
        result = compute_class_metrics("NonExistent", registry)
        assert result is None

    def test_returns_all_expected_keys(self):
        registry = build_registry({"a.py": SIMPLE_CLASS})
        result = compute_class_metrics("Animal", registry)
        expected_keys = {
            "class_name",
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
            "cc_mean",
            "cc_max",
            "cc_sum",
        }
        assert expected_keys == set(result.keys())


class TestGetClassesInFile:
    def test_single_file(self):
        registry = build_registry({"a.py": SIMPLE_CLASS})
        classes = get_classes_in_file("a.py", registry)
        assert "Animal" in classes

    def test_multi_file(self):
        registry = build_registry({"a.py": MULTI_FILE_A, "b.py": MULTI_FILE_B})
        a_classes = get_classes_in_file("a.py", registry)
        b_classes = get_classes_in_file("b.py", registry)
        assert a_classes == ["Parent"]
        assert set(b_classes) == {"ChildA", "ChildB"}

    def test_no_classes(self):
        registry = build_registry({"a.py": "x = 1"})
        assert get_classes_in_file("a.py", registry) == []
