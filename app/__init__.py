import hashlib
import os

import click
from flask import Flask, jsonify, redirect, render_template, request, url_for
from flask_login import current_user

from app.bootstrap import initialize_database
from app.config import Config
from app.extensions import csrf, db, login_manager, migrate
from app.models import Notification, ProjectConfig, User

def create_app() -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config["AVATAR_UPLOAD_FOLDER"] = os.path.join(app.static_folder, "uploads", "avatars")

    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    login_manager.init_app(app)

    from app.auth_routes import auth_blueprint
    from app.api_routes import api_blueprint
    from app.routes import main_blueprint

    app.register_blueprint(auth_blueprint, url_prefix="/auth")
    app.register_blueprint(api_blueprint)
    app.register_blueprint(main_blueprint)

    @login_manager.user_loader
    def load_user(user_id: str):
        return db.session.get(User, int(user_id))

    @app.context_processor
    def inject_project_config():
        def avatar_url_for(user: User) -> str | None:
            if user and user.avatar_filename:
                return url_for("static", filename=f"uploads/avatars/{user.avatar_filename}")
            if not user or not user.email:
                return None
            normalized_email = user.email.strip().lower().encode("utf-8")
            digest = hashlib.md5(normalized_email).hexdigest()
            # Use d=404 so missing Gravatar images can fall back to Bootstrap UI avatars.
            return f"https://www.gravatar.com/avatar/{digest}?d=404&s=96"

        return {
            "project_config": ProjectConfig.get_or_create(),
            "avatar_url_for": avatar_url_for,
            "unread_notification_count": Notification.query.filter_by(
                user_id=current_user.id, is_read=False
            ).count()
            if getattr(current_user, "is_authenticated", False)
            else 0,
        }

    @app.before_request
    def enforce_authentication_rules():
        if request.endpoint is None:
            return None

        public_endpoints = {
            "main.landing",
            "main.health",
            "auth.login",
            "auth.register",
            "auth.verify_email",
            "auth.forgot_password",
            "auth.reset_password",
            "auth.resend_verification",
        }

        always_allowed_for_authenticated = {
            "auth.change_password",
            "auth.logout",
        }

        if request.endpoint.startswith("static"):
            return None

        if current_user.is_authenticated:
            if current_user.must_change_password and request.endpoint not in always_allowed_for_authenticated:
                return redirect(url_for("auth.change_password"))
            return None

        if request.endpoint in public_endpoints:
            return None

        return redirect(url_for("auth.login", next=request.path))

    with app.app_context():
        os.makedirs(app.config["AVATAR_UPLOAD_FOLDER"], exist_ok=True)
        initialize_database()

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(_error):
        return render_template("errors/500.html"), 500

    @app.cli.command("seed")
    @click.option("--demo-user", is_flag=True, help="Create a demo standard user.")
    def seed_command(demo_user: bool):
        from app.extensions import db
        from app.models import ProjectConfig, User

        ProjectConfig.get_or_create()
        admin_user = User.query.filter_by(username="admin").first()
        if admin_user is None:
            admin_user = User(
                username="admin",
                email="admin@local.test",
                email_verified=True,
                role="admin",
                must_change_password=True,
            )
            admin_user.set_password("admin")
            db.session.add(admin_user)

        if demo_user and User.query.filter_by(username="demo").first() is None:
            demo = User(
                username="demo",
                email="demo@local.test",
                email_verified=True,
                role="user",
                must_change_password=False,
            )
            demo.set_password("demo123")
            db.session.add(demo)

        db.session.commit()
        click.echo("Seed complete.")

    return app
