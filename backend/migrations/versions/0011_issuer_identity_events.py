"""Add append-only issuer identity events."""

from alembic import op
import sqlalchemy as sa

revision = "0011_issuer_identity_events"
down_revision = "0010_issuer_legal_name_status"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "issuer_identity_events",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("issuer_id", sa.String(36), sa.ForeignKey("issuers.id"), nullable=False),
        sa.Column("previous_legal_name", sa.String(240), nullable=True),
        sa.Column("previous_status", sa.String(20), nullable=False),
        sa.Column("legal_name", sa.String(240), nullable=False),
        sa.Column("evidence_ref", sa.String(500), nullable=False),
        sa.Column("reviewed_by", sa.String(160), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_issuer_identity_events_issuer_id", "issuer_identity_events", ["issuer_id"])


def downgrade():
    op.drop_index("ix_issuer_identity_events_issuer_id", table_name="issuer_identity_events")
    op.drop_table("issuer_identity_events")
