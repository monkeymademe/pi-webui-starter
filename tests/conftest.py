from pathlib import Path

import pytest

from app import create_app
from app.config import Config
from app.extensions import db
from app.models import User


@pytest.fixture
def app(tmp_path: Path):
    db_path = tmp_path / "test.db"
    Config.SQLALCHEMY_DATABASE_URI = f"sqlite:///{db_path}"
    Config.REQUIRE_EMAIL_VERIFICATION = False
    Config.ENABLE_PASSWORD_RESET = True
    app = create_app()
    app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)

    with app.app_context():
        user = User.query.filter_by(username="tester").first()
        if user is None:
            user = User(
                username="tester",
                email="tester@local.test",
                email_verified=True,
                role="user",
                must_change_password=False,
            )
            user.set_password("tester123")
            db.session.add(user)
            db.session.commit()

    yield app


@pytest.fixture
def client(app):
    return app.test_client()
