"""Add remediation_approvals and remediation_audit_logs tables

Revision ID: 0004_remediation_approvals
Revises: 0003_incident_thread_id
Create Date: 2026-12-04
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0004_remediation_approvals"
down_revision: Union[str, None] = "0003_incident_thread_id"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "remediation_approvals",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("action_id", sa.String(length=64), nullable=False),
        sa.Column(
            "incident_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("incidents.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("thread_id", sa.String(length=128), nullable=False),
        sa.Column("action_type", sa.String(length=64), nullable=False),
        sa.Column("target_project", sa.String(length=64), nullable=False),
        sa.Column("target_service", sa.String(length=64), nullable=False),
        sa.Column("target_container", sa.String(length=128), nullable=False),
        sa.Column("action_description", sa.Text(), nullable=False),
        sa.Column("justification", sa.Text(), nullable=False),
        sa.Column("supporting_evidence", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("risk_level", sa.String(length=32), nullable=False, server_default="low"),
        sa.Column("expected_result", sa.Text(), nullable=False),
        sa.Column("approval_payload_hash", sa.String(length=64), nullable=False),
        sa.Column("approval_status", sa.String(length=32), nullable=False, server_default="PENDING"),
        sa.Column("decision_by", sa.String(length=128), nullable=True),
        sa.Column("decision_note", sa.Text(), nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("executed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("execution_result", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("verification_outcome", sa.String(length=32), nullable=True),
        sa.Column("verification_details", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_remediation_approvals_action_id", "remediation_approvals", ["action_id"], unique=True)
    op.create_index("ix_remediation_approvals_incident_id", "remediation_approvals", ["incident_id"])
    op.create_index("ix_remediation_approvals_thread_id", "remediation_approvals", ["thread_id"])
    op.create_index("ix_remediation_approvals_status", "remediation_approvals", ["approval_status"])

    op.create_table(
        "remediation_audit_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("action_id", sa.String(length=64), nullable=False),
        sa.Column(
            "incident_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("incidents.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("thread_id", sa.String(length=128), nullable=False),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("actor", sa.String(length=64), nullable=False),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_remediation_audit_logs_action_id", "remediation_audit_logs", ["action_id"])
    op.create_index("ix_remediation_audit_logs_incident_id", "remediation_audit_logs", ["incident_id"])
    op.create_index("ix_remediation_audit_logs_event_type", "remediation_audit_logs", ["event_type"])


def downgrade() -> None:
    op.drop_index("ix_remediation_audit_logs_event_type", table_name="remediation_audit_logs")
    op.drop_index("ix_remediation_audit_logs_incident_id", table_name="remediation_audit_logs")
    op.drop_index("ix_remediation_audit_logs_action_id", table_name="remediation_audit_logs")
    op.drop_table("remediation_audit_logs")
    op.drop_index("ix_remediation_approvals_status", table_name="remediation_approvals")
    op.drop_index("ix_remediation_approvals_thread_id", table_name="remediation_approvals")
    op.drop_index("ix_remediation_approvals_incident_id", table_name="remediation_approvals")
    op.drop_index("ix_remediation_approvals_action_id", table_name="remediation_approvals")
    op.drop_table("remediation_approvals")
