"""Add audit log and email verification

Revision ID: 2f8d4bb5f4b1
Revises: e5aa90d019d8
Create Date: 2026-02-26 12:00:00.000000
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "2f8d4bb5f4b1"
down_revision = "e5aa90d019d8"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    user_columns = {column["name"] for column in inspector.get_columns("user")}

    if "email_verified" not in user_columns:
        with op.batch_alter_table("user", schema=None) as batch_op:
            batch_op.add_column(sa.Column("email_verified", sa.Boolean(), nullable=False, server_default=sa.false()))

    if not inspector.has_table("audit_log"):
        op.create_table(
            "audit_log",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("actor_user_id", sa.Integer(), nullable=True),
            sa.Column("action", sa.String(length=120), nullable=False),
            sa.Column("target_type", sa.String(length=120), nullable=True),
            sa.Column("target_id", sa.String(length=120), nullable=True),
            sa.Column("details", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["actor_user_id"], ["user.id"]),
            sa.PrimaryKeyConstraint("id"),
        )


def downgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if inspector.has_table("audit_log"):
        op.drop_table("audit_log")

    user_columns = {column["name"] for column in inspector.get_columns("user")}
    if "email_verified" in user_columns:
        with op.batch_alter_table("user", schema=None) as batch_op:
            batch_op.drop_column("email_verified")
