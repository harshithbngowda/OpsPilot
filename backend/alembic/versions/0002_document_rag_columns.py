"""Add content_hash and source_reference to documents

Revision ID: 0002_document_rag_columns
Revises: 0001_initial_schema
Create Date: 2026-12-04
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0002_document_rag_columns"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("documents", sa.Column("content_hash", sa.String(length=64), nullable=True))
    op.add_column("documents", sa.Column("source_reference", sa.String(length=512), nullable=True))
    op.create_index("ix_documents_content_hash", "documents", ["content_hash"])


def downgrade() -> None:
    op.drop_index("ix_documents_content_hash", table_name="documents")
    op.drop_column("documents", "source_reference")
    op.drop_column("documents", "content_hash")
