from sqlalchemy import text

from app.extensions import db
from app.models import ProjectConfig, User


def initialize_database() -> None:
    db.create_all()
    _ensure_user_role_column()
    _ensure_user_email_column()
    _ensure_user_email_verified_column()
    _ensure_user_full_name_column()
    _ensure_user_avatar_filename_column()
    _ensure_user_failed_login_attempts_column()
    _ensure_user_locked_until_column()

    if User.query.filter_by(username="admin").first() is None:
        admin_user = User(
            username="admin",
            email="admin@local.test",
            email_verified=True,
            role="admin",
            must_change_password=True,
        )
        admin_user.set_password("admin")
        db.session.add(admin_user)
    else:
        admin_user = User.query.filter_by(username="admin").first()
        if admin_user:
            if admin_user.role != "admin":
                admin_user.role = "admin"
            if not admin_user.email:
                admin_user.email = "admin@local.test"
            if admin_user.email == "admin@local.test" and not admin_user.email_verified:
                admin_user.email_verified = True

    ProjectConfig.get_or_create()
    db.session.commit()


def _ensure_user_role_column() -> None:
    columns_result = db.session.execute(text("PRAGMA table_info('user')"))
    column_names = {row[1] for row in columns_result}
    if "role" in column_names:
        return

    db.session.execute(text("ALTER TABLE 'user' ADD COLUMN role VARCHAR(20) NOT NULL DEFAULT 'user'"))
    db.session.commit()


def _ensure_user_email_column() -> None:
    columns_result = db.session.execute(text("PRAGMA table_info('user')"))
    column_names = {row[1] for row in columns_result}
    if "email" in column_names:
        return

    db.session.execute(text("ALTER TABLE 'user' ADD COLUMN email VARCHAR(255)"))
    db.session.commit()


def _ensure_user_full_name_column() -> None:
    columns_result = db.session.execute(text("PRAGMA table_info('user')"))
    column_names = {row[1] for row in columns_result}
    if "full_name" in column_names:
        return

    db.session.execute(text("ALTER TABLE 'user' ADD COLUMN full_name VARCHAR(120)"))
    db.session.commit()


def _ensure_user_email_verified_column() -> None:
    columns_result = db.session.execute(text("PRAGMA table_info('user')"))
    column_names = {row[1] for row in columns_result}
    if "email_verified" in column_names:
        return

    db.session.execute(text("ALTER TABLE 'user' ADD COLUMN email_verified BOOLEAN NOT NULL DEFAULT 0"))
    db.session.commit()


def _ensure_user_avatar_filename_column() -> None:
    columns_result = db.session.execute(text("PRAGMA table_info('user')"))
    column_names = {row[1] for row in columns_result}
    if "avatar_filename" in column_names:
        return

    db.session.execute(text("ALTER TABLE 'user' ADD COLUMN avatar_filename VARCHAR(255)"))
    db.session.commit()


def _ensure_user_failed_login_attempts_column() -> None:
    columns_result = db.session.execute(text("PRAGMA table_info('user')"))
    column_names = {row[1] for row in columns_result}
    if "failed_login_attempts" in column_names:
        return

    db.session.execute(text("ALTER TABLE 'user' ADD COLUMN failed_login_attempts INTEGER NOT NULL DEFAULT 0"))
    db.session.commit()


def _ensure_user_locked_until_column() -> None:
    columns_result = db.session.execute(text("PRAGMA table_info('user')"))
    column_names = {row[1] for row in columns_result}
    if "locked_until" in column_names:
        return

    db.session.execute(text("ALTER TABLE 'user' ADD COLUMN locked_until DATETIME"))
    db.session.commit()
