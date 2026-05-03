"""post-training layer: datasets, versions, samples, evaluations, eval_results

Revision ID: 002
Revises: 001
Create Date: 2026-04-29

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "datasets",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("owner", sa.String(length=255), nullable=False, server_default="local"),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "tags",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name", name="uq_datasets_name"),
    )
    op.create_index(op.f("ix_datasets_name"), "datasets", ["name"], unique=False)

    op.create_table(
        "dataset_versions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("dataset_id", sa.Integer(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("parent_version_id", sa.Integer(), nullable=True),
        sa.Column("sample_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("change_summary", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="tagged"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["parent_version_id"], ["dataset_versions.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("dataset_id", "version", name="uq_dataset_versions_dataset_version"),
    )
    op.create_index(
        op.f("ix_dataset_versions_dataset_id"),
        "dataset_versions",
        ["dataset_id"],
        unique=False,
    )

    op.create_table(
        "dataset_samples",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("dataset_version_id", sa.Integer(), nullable=False),
        sa.Column("idx", sa.Integer(), nullable=False),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("response", sa.Text(), nullable=False),
        sa.Column("source", sa.String(length=32), nullable=False, server_default="human"),
        sa.Column(
            "metadata",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.ForeignKeyConstraint(
            ["dataset_version_id"], ["dataset_versions.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_dataset_samples_dataset_version_id"),
        "dataset_samples",
        ["dataset_version_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_dataset_samples_content_hash"),
        "dataset_samples",
        ["content_hash"],
        unique=False,
    )

    # Trigram extension + indexes for sample search (best-effort: skip if perms missing)
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_dataset_samples_prompt_trgm "
        "ON dataset_samples USING gin (prompt gin_trgm_ops)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_dataset_samples_response_trgm "
        "ON dataset_samples USING gin (response gin_trgm_ops)"
    )

    op.add_column(
        "runs",
        sa.Column("dataset_version_id", sa.Integer(), nullable=True),
    )
    op.add_column(
        "runs",
        sa.Column("method", sa.String(length=32), nullable=True),
    )
    op.create_foreign_key(
        "fk_runs_dataset_version_id_dataset_versions",
        "runs",
        "dataset_versions",
        ["dataset_version_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        op.f("ix_runs_dataset_version_id"), "runs", ["dataset_version_id"], unique=False
    )

    op.create_table(
        "evaluations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("run_id", sa.Integer(), nullable=False),
        sa.Column("eval_dataset_version_id", sa.Integer(), nullable=True),
        sa.Column("suite_name", sa.String(length=255), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["run_id"], ["runs.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["eval_dataset_version_id"], ["dataset_versions.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_evaluations_run_id"), "evaluations", ["run_id"], unique=False)

    op.create_table(
        "eval_results",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("evaluation_id", sa.Integer(), nullable=False),
        sa.Column("metric_name", sa.String(length=128), nullable=False),
        sa.Column("value", sa.Numeric(precision=20, scale=6), nullable=False),
        sa.Column("model_output", sa.Text(), nullable=True),
        sa.Column("sample_idx", sa.Integer(), nullable=True),
        sa.Column("passed", sa.Boolean(), nullable=True),
        sa.ForeignKeyConstraint(["evaluation_id"], ["evaluations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_eval_results_evaluation_id"),
        "eval_results",
        ["evaluation_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_eval_results_metric_name"),
        "eval_results",
        ["metric_name"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_eval_results_metric_name"), table_name="eval_results")
    op.drop_index(op.f("ix_eval_results_evaluation_id"), table_name="eval_results")
    op.drop_table("eval_results")

    op.drop_index(op.f("ix_evaluations_run_id"), table_name="evaluations")
    op.drop_table("evaluations")

    op.drop_index(op.f("ix_runs_dataset_version_id"), table_name="runs")
    op.drop_constraint(
        "fk_runs_dataset_version_id_dataset_versions", "runs", type_="foreignkey"
    )
    op.drop_column("runs", "method")
    op.drop_column("runs", "dataset_version_id")

    op.execute("DROP INDEX IF EXISTS ix_dataset_samples_response_trgm")
    op.execute("DROP INDEX IF EXISTS ix_dataset_samples_prompt_trgm")
    op.drop_index(
        op.f("ix_dataset_samples_content_hash"), table_name="dataset_samples"
    )
    op.drop_index(
        op.f("ix_dataset_samples_dataset_version_id"), table_name="dataset_samples"
    )
    op.drop_table("dataset_samples")

    op.drop_index(op.f("ix_dataset_versions_dataset_id"), table_name="dataset_versions")
    op.drop_table("dataset_versions")

    op.drop_index(op.f("ix_datasets_name"), table_name="datasets")
    op.drop_table("datasets")
