"""Add thread_id to incidents for LangGraph checkpointing

Revision ID: 0003_incident_thread_id
Revises: 0002_document_rag_columns
Create Date: 2026-12-04
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0003_incident_thread_id"
down_revision: Union[str, None] = "0002_document_rag_columns"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("incidents", sa.Column("thread_id", sa.String(length=128), nullable=True))
    op.create_index("ix_incidents_thread_id", "incidents", ["thread_id"])


def downgrade() -> None:
    op.drop_index("ix_incidents_thread_id", table_name="incidents")
    op.drop_column("incidents", "thread_id")
