"""Add lint, security, dependency, and maintainability columns.

Revision ID: 002
Revises: 001
Create Date: 2026-12-26
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("analyses", sa.Column("declared_dependencies", sa.Integer(), nullable=True))
    op.add_column("analyses", sa.Column("dependency_manifest", sa.String(200), nullable=True))
    op.add_column("analyses", sa.Column("dependency_audit_status", sa.String(40), nullable=True))
    op.add_column("analyses", sa.Column("dependency_vuln_count", sa.Integer(), nullable=True))
    op.add_column("analyses", sa.Column("total_ruff_issues", sa.Integer(), nullable=True))
    op.add_column("analyses", sa.Column("total_bandit_high", sa.Integer(), nullable=True))
    op.add_column("analyses", sa.Column("maintainability_score", sa.Float(), nullable=True))

    op.add_column("file_metrics", sa.Column("fan_in", sa.Integer(), nullable=True))
    op.add_column("file_metrics", sa.Column("ruff_issues", sa.Integer(), nullable=True))
    op.add_column("file_metrics", sa.Column("ruff_errors", sa.Integer(), nullable=True))
    op.add_column("file_metrics", sa.Column("ruff_warnings", sa.Integer(), nullable=True))
    op.add_column("file_metrics", sa.Column("bandit_issues", sa.Integer(), nullable=True))
    op.add_column("file_metrics", sa.Column("bandit_high", sa.Integer(), nullable=True))
    op.add_column("file_metrics", sa.Column("bandit_medium", sa.Integer(), nullable=True))
    op.add_column("file_metrics", sa.Column("bandit_low", sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column("file_metrics", "bandit_low")
    op.drop_column("file_metrics", "bandit_medium")
    op.drop_column("file_metrics", "bandit_high")
    op.drop_column("file_metrics", "bandit_issues")
    op.drop_column("file_metrics", "ruff_warnings")
    op.drop_column("file_metrics", "ruff_errors")
    op.drop_column("file_metrics", "ruff_issues")
    op.drop_column("file_metrics", "fan_in")
    op.drop_column("analyses", "maintainability_score")
    op.drop_column("analyses", "total_bandit_high")
    op.drop_column("analyses", "total_ruff_issues")
    op.drop_column("analyses", "dependency_vuln_count")
    op.drop_column("analyses", "dependency_audit_status")
    op.drop_column("analyses", "dependency_manifest")
    op.drop_column("analyses", "declared_dependencies")
