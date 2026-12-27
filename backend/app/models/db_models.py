from datetime import UTC, datetime

from sqlalchemy import Column, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


class Analysis(Base):
    __tablename__ = "analyses"

    id = Column(Integer, primary_key=True, autoincrement=True)
    repo_url = Column(String(500), nullable=False)
    repo_name = Column(String(200), nullable=False)
    branch = Column(String(100), default="main")
    tag = Column(String(200), nullable=True)
    commit_hash = Column(String(40), nullable=True)
    status = Column(
        String(20), default="pending"
    )  # pending/cloning/analyzing/generating/done/failed
    error_message = Column(Text, nullable=True)

    # Summary stats
    total_files = Column(Integer, default=0)
    total_classes = Column(Integer, default=0)
    total_functions = Column(Integer, default=0)
    declared_dependencies = Column(Integer, nullable=True)
    dependency_manifest = Column(String(200), nullable=True)
    dependency_audit_status = Column(String(40), nullable=True)
    dependency_vuln_count = Column(Integer, nullable=True)
    total_ruff_issues = Column(Integer, nullable=True)
    total_bandit_high = Column(Integer, nullable=True)
    maintainability_score = Column(Float, nullable=True)

    # Timestamps
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))
    completed_at = Column(DateTime, nullable=True)
    analysis_duration_sec = Column(Float, nullable=True)

    # Relationships
    file_metrics = relationship(
        "FileMetric", back_populates="analysis", cascade="all, delete-orphan"
    )
    class_metrics = relationship(
        "ClassMetric", back_populates="analysis", cascade="all, delete-orphan"
    )
    function_metrics = relationship(
        "FunctionMetric", back_populates="analysis", cascade="all, delete-orphan"
    )
    logs = relationship("AnalysisLog", back_populates="analysis", cascade="all, delete-orphan")


class FileMetric(Base):
    __tablename__ = "file_metrics"
    __table_args__ = (Index("idx_file_metrics_analysis", "analysis_id"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    analysis_id = Column(Integer, ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False)
    file_path = Column(String(500), nullable=False)
    relative_path = Column(String(500), nullable=False)

    # Raw / Size Metrics
    loc = Column(Integer, nullable=True)
    sloc = Column(Integer, nullable=True)
    lloc = Column(Integer, nullable=True)
    cloc = Column(Integer, nullable=True)
    blank = Column(Integer, nullable=True)
    comments_ratio = Column(Float, nullable=True)

    # Cyclomatic Complexity (aggregates)
    cc_mean = Column(Float, nullable=True)
    cc_max = Column(Integer, nullable=True)
    cc_min = Column(Integer, nullable=True)
    cc_sum = Column(Integer, nullable=True)
    cc_rank = Column(String(1), nullable=True)
    num_functions = Column(Integer, nullable=True)
    num_classes = Column(Integer, nullable=True)
    num_methods = Column(Integer, nullable=True)

    # Maintainability Index
    mi_score = Column(Float, nullable=True)
    mi_rank = Column(String(1), nullable=True)

    # Halstead Metrics
    h1 = Column(Integer, nullable=True)
    h2 = Column(Integer, nullable=True)
    n1 = Column(Integer, nullable=True)
    n2 = Column(Integer, nullable=True)
    vocabulary = Column(Integer, nullable=True)
    length = Column(Integer, nullable=True)
    calculated_length = Column(Float, nullable=True)
    volume = Column(Float, nullable=True)
    difficulty = Column(Float, nullable=True)
    effort = Column(Float, nullable=True)
    time = Column(Float, nullable=True)
    bugs_halstead = Column(Float, nullable=True)

    # Git / History Metrics
    age_days = Column(Integer, nullable=True)
    revisions = Column(Integer, nullable=True)
    authors = Column(Integer, nullable=True)
    avg_loc_added = Column(Float, nullable=True)
    avg_loc_deleted = Column(Float, nullable=True)

    # Pylint Metrics
    pylint_score = Column(Float, nullable=True)
    pylint_errors = Column(Integer, nullable=True)
    pylint_warnings = Column(Integer, nullable=True)
    pylint_conventions = Column(Integer, nullable=True)
    pylint_refactors = Column(Integer, nullable=True)

    # Dependency Metrics
    imports_count = Column(Integer, nullable=True)
    stdlib_imports = Column(Integer, nullable=True)
    third_party_imports = Column(Integer, nullable=True)
    internal_imports = Column(Integer, nullable=True)
    fan_out = Column(Integer, nullable=True)
    fan_in = Column(Integer, nullable=True)

    # Ruff lint metrics
    ruff_issues = Column(Integer, nullable=True)
    ruff_errors = Column(Integer, nullable=True)
    ruff_warnings = Column(Integer, nullable=True)

    # Bandit security metrics
    bandit_issues = Column(Integer, nullable=True)
    bandit_high = Column(Integer, nullable=True)
    bandit_medium = Column(Integer, nullable=True)
    bandit_low = Column(Integer, nullable=True)

    # Relationship
    analysis = relationship("Analysis", back_populates="file_metrics")


class ClassMetric(Base):
    __tablename__ = "class_metrics"
    __table_args__ = (Index("idx_class_metrics_analysis", "analysis_id"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    analysis_id = Column(Integer, ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False)
    file_path = Column(String(500), nullable=False)
    relative_path = Column(String(500), nullable=False)
    class_name = Column(String(200), nullable=False)

    # OO / CK Metrics
    wmc = Column(Integer, nullable=True)
    dit = Column(Integer, nullable=True)
    noc = Column(Integer, nullable=True)
    cbo = Column(Integer, nullable=True)
    rfc = Column(Integer, nullable=True)
    lcom = Column(Float, nullable=True)
    nom = Column(Integer, nullable=True)
    nof = Column(Integer, nullable=True)
    nosf = Column(Integer, nullable=True)
    nosm = Column(Integer, nullable=True)
    norm = Column(Integer, nullable=True)
    noc_methods = Column(Integer, nullable=True)
    loc_class = Column(Integer, nullable=True)

    # CC aggregate for this class
    cc_mean = Column(Float, nullable=True)
    cc_max = Column(Integer, nullable=True)
    cc_sum = Column(Integer, nullable=True)

    # Relationship
    analysis = relationship("Analysis", back_populates="class_metrics")


class FunctionMetric(Base):
    __tablename__ = "function_metrics"
    __table_args__ = (Index("idx_func_metrics_analysis", "analysis_id"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    analysis_id = Column(Integer, ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False)
    file_path = Column(String(500), nullable=False)
    relative_path = Column(String(500), nullable=False)
    class_name = Column(String(200), nullable=True)  # null if top-level function
    function_name = Column(String(200), nullable=False)
    start_line = Column(Integer, nullable=True)
    end_line = Column(Integer, nullable=True)

    # Cyclomatic Complexity
    cc = Column(Integer, nullable=True)
    cc_rank = Column(String(1), nullable=True)

    # Halstead Metrics (per function)
    h1 = Column(Integer, nullable=True)
    h2 = Column(Integer, nullable=True)
    n1 = Column(Integer, nullable=True)
    n2 = Column(Integer, nullable=True)
    vocabulary = Column(Integer, nullable=True)
    length = Column(Integer, nullable=True)
    calculated_length = Column(Float, nullable=True)
    volume = Column(Float, nullable=True)
    difficulty = Column(Float, nullable=True)
    effort = Column(Float, nullable=True)
    time = Column(Float, nullable=True)
    bugs_halstead = Column(Float, nullable=True)

    # Relationship
    analysis = relationship("Analysis", back_populates="function_metrics")


class AnalysisLog(Base):
    __tablename__ = "analysis_logs"
    __table_args__ = (Index("idx_logs_analysis", "analysis_id"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    analysis_id = Column(Integer, ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False)
    timestamp = Column(DateTime, default=lambda: datetime.now(UTC))
    level = Column(String(10), default="INFO")  # INFO, WARNING, ERROR
    message = Column(Text, nullable=False)
    step = Column(String(50), nullable=True)  # cloning, analyzing, git_analysis, generating_csv

    # Relationship
    analysis = relationship("Analysis", back_populates="logs")
