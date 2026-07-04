"""Initial schema — all existing tables.

Revision ID: 001
Revises: None
Create Date: 2026-04-14
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("email", sa.String(255), unique=True, nullable=False, index=True),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(200), nullable=True),
        sa.Column("is_active", sa.Boolean(), default=True),
        sa.Column("created_at", sa.DateTime()),
    )

    op.create_table(
        "analyses",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("repo_url", sa.String(500), nullable=False),
        sa.Column("repo_name", sa.String(200), nullable=False),
        sa.Column("branch", sa.String(100), default="main"),
        sa.Column("tag", sa.String(200), nullable=True),
        sa.Column("commit_hash", sa.String(40), nullable=True),
        sa.Column("status", sa.String(20), default="pending"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("total_files", sa.Integer(), default=0),
        sa.Column("total_classes", sa.Integer(), default=0),
        sa.Column("total_functions", sa.Integer(), default=0),
        sa.Column("created_at", sa.DateTime()),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("analysis_duration_sec", sa.Float(), nullable=True),
    )

    op.create_table(
        "file_metrics",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("analysis_id", sa.Integer(), sa.ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("file_path", sa.String(500), nullable=False),
        sa.Column("relative_path", sa.String(500), nullable=False),
        sa.Column("loc", sa.Integer()), sa.Column("sloc", sa.Integer()),
        sa.Column("lloc", sa.Integer()), sa.Column("cloc", sa.Integer()),
        sa.Column("blank", sa.Integer()), sa.Column("comments_ratio", sa.Float()),
        sa.Column("cc_mean", sa.Float()), sa.Column("cc_max", sa.Integer()),
        sa.Column("cc_min", sa.Integer()), sa.Column("cc_sum", sa.Integer()),
        sa.Column("cc_rank", sa.String(1)), sa.Column("num_functions", sa.Integer()),
        sa.Column("num_classes", sa.Integer()), sa.Column("num_methods", sa.Integer()),
        sa.Column("mi_score", sa.Float()), sa.Column("mi_rank", sa.String(1)),
        sa.Column("h1", sa.Integer()), sa.Column("h2", sa.Integer()),
        sa.Column("n1", sa.Integer()), sa.Column("n2", sa.Integer()),
        sa.Column("vocabulary", sa.Integer()), sa.Column("length", sa.Integer()),
        sa.Column("calculated_length", sa.Float()), sa.Column("volume", sa.Float()),
        sa.Column("difficulty", sa.Float()), sa.Column("effort", sa.Float()),
        sa.Column("time", sa.Float()), sa.Column("bugs_halstead", sa.Float()),
        sa.Column("age_days", sa.Integer()), sa.Column("revisions", sa.Integer()),
        sa.Column("authors", sa.Integer()), sa.Column("avg_loc_added", sa.Float()),
        sa.Column("avg_loc_deleted", sa.Float()),
        sa.Column("pylint_score", sa.Float()), sa.Column("pylint_errors", sa.Integer()),
        sa.Column("pylint_warnings", sa.Integer()), sa.Column("pylint_conventions", sa.Integer()),
        sa.Column("pylint_refactors", sa.Integer()),
        sa.Column("imports_count", sa.Integer()), sa.Column("stdlib_imports", sa.Integer()),
        sa.Column("third_party_imports", sa.Integer()), sa.Column("internal_imports", sa.Integer()),
        sa.Column("fan_out", sa.Integer()),
    )
    op.create_index("idx_file_metrics_analysis", "file_metrics", ["analysis_id"])

    op.create_table(
        "class_metrics",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("analysis_id", sa.Integer(), sa.ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("file_path", sa.String(500), nullable=False),
        sa.Column("relative_path", sa.String(500), nullable=False),
        sa.Column("class_name", sa.String(200), nullable=False),
        sa.Column("wmc", sa.Integer()), sa.Column("dit", sa.Integer()),
        sa.Column("noc", sa.Integer()), sa.Column("cbo", sa.Integer()),
        sa.Column("rfc", sa.Integer()), sa.Column("lcom", sa.Float()),
        sa.Column("nom", sa.Integer()), sa.Column("nof", sa.Integer()),
        sa.Column("nosf", sa.Integer()), sa.Column("nosm", sa.Integer()),
        sa.Column("norm", sa.Integer()), sa.Column("noc_methods", sa.Integer()),
        sa.Column("loc_class", sa.Integer()),
        sa.Column("cc_mean", sa.Float()), sa.Column("cc_max", sa.Integer()),
        sa.Column("cc_sum", sa.Integer()),
    )
    op.create_index("idx_class_metrics_analysis", "class_metrics", ["analysis_id"])

    op.create_table(
        "function_metrics",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("analysis_id", sa.Integer(), sa.ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("file_path", sa.String(500), nullable=False),
        sa.Column("relative_path", sa.String(500), nullable=False),
        sa.Column("class_name", sa.String(200), nullable=True),
        sa.Column("function_name", sa.String(200), nullable=False),
        sa.Column("start_line", sa.Integer()), sa.Column("end_line", sa.Integer()),
        sa.Column("cc", sa.Integer()), sa.Column("cc_rank", sa.String(1)),
        sa.Column("h1", sa.Integer()), sa.Column("h2", sa.Integer()),
        sa.Column("n1", sa.Integer()), sa.Column("n2", sa.Integer()),
        sa.Column("vocabulary", sa.Integer()), sa.Column("length", sa.Integer()),
        sa.Column("calculated_length", sa.Float()), sa.Column("volume", sa.Float()),
        sa.Column("difficulty", sa.Float()), sa.Column("effort", sa.Float()),
        sa.Column("time", sa.Float()), sa.Column("bugs_halstead", sa.Float()),
    )
    op.create_index("idx_func_metrics_analysis", "function_metrics", ["analysis_id"])

    op.create_table(
        "analysis_logs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("analysis_id", sa.Integer(), sa.ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("timestamp", sa.DateTime()),
        sa.Column("level", sa.String(10), default="INFO"),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("step", sa.String(50), nullable=True),
    )
    op.create_index("idx_logs_analysis", "analysis_logs", ["analysis_id"])


def downgrade() -> None:
    op.drop_table("analysis_logs")
    op.drop_table("function_metrics")
    op.drop_table("class_metrics")
    op.drop_table("file_metrics")
    op.drop_table("analyses")
    op.drop_table("users")
