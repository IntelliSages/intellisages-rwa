"""Allow issuers whose legal name is unknown.

legal_name becomes nullable. legal_name_status records whether the name is
evidenced or unknown, and provider_label keeps the name a data provider lists
the issuer under (discovery data, never a legal identity).
"""

from alembic import op
import sqlalchemy as sa

revision = "0010_issuer_legal_name_status"
down_revision = "0009_deployment_verification"
branch_labels = None
depends_on = None

CHECK = (
    "(legal_name_status = 'evidenced' AND legal_name IS NOT NULL) "
    "OR (legal_name_status = 'unknown' AND legal_name IS NULL)"
)


def upgrade():
    with op.batch_alter_table("issuers") as batch:
        batch.add_column(sa.Column(
            "legal_name_status", sa.String(20), nullable=False, server_default="evidenced"))
        batch.add_column(sa.Column("provider_label", sa.String(240), nullable=True))
        batch.alter_column("legal_name", existing_type=sa.String(240), nullable=True)
        batch.create_check_constraint("ck_issuer_legal_name_status", CHECK)


def downgrade():
    bind = op.get_bind()
    unknown = bind.execute(sa.text(
        "SELECT COUNT(*) FROM issuers WHERE legal_name_status = 'unknown'")).scalar()
    if unknown:
        raise RuntimeError(
            "Cannot downgrade: issuers with an unknown legal name exist. "
            "Give each an evidenced legal name or remove it first.")
    with op.batch_alter_table("issuers") as batch:
        batch.drop_constraint("ck_issuer_legal_name_status", type_="check")
        batch.alter_column("legal_name", existing_type=sa.String(240), nullable=False)
        batch.drop_column("provider_label")
        batch.drop_column("legal_name_status")
