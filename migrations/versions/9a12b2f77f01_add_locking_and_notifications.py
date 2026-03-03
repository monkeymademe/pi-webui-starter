"""Add account lock fields and notifications

Revision ID: 9a12b2f77f01
Revises: 2f8d4bb5f4b1
Create Date: 2026-02-26 13:00:00.000000
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "9a12b2f77f01"
down_revision = "2f8d4bb5f4b1"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    user_columns = {column["name"] for column in inspector.get_columns("user")}

    with op.batch_alter_table("user", schema=None) as batch_op:
        if "failed_login_attempts" not in user_columns:
            batch_op.add_column(sa.Column("failed_login_attempts", sa.Integer(), nullable=False, server_default="0"))
        if "locked_until" not in user_columns:
            batch_op.add_column(sa.Column("locked_until", sa.DateTime(), nullable=True))

    if not inspector.has_table("notification"):
        op.create_table(
            "notification",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("title", sa.String(length=120), nullable=False),
            sa.Column("message", sa.String(length=300), nullable=False),
            sa.Column("level", sa.String(length=20), nullable=False),
            sa.Column("is_read", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], ["user.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(op.f("ix_notification_user_id"), "notification", ["user_id"], unique=False)


def downgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if inspector.has_table("notification"):
        op.drop_index(op.f("ix_notification_user_id"), table_name="notification")
        op.drop_table("notification")

    user_columns = {column["name"] for column in inspector.get_columns("user")}
    with op.batch_alter_table("user", schema=None) as batch_op:
        if "locked_until" in user_columns:
            batch_op.drop_column("locked_until")
        if "failed_login_attempts" in user_columns:
            batch_op.drop_column("failed_login_attempts")
