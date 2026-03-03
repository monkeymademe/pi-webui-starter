from urllib.parse import urlparse
from datetime import datetime, timedelta

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app.audit import log_audit
from app.extensions import db
from app.notifications import push_notification
from app.models import ProjectConfig, User


auth_blueprint = Blueprint("auth", __name__)


def _is_safe_next_url(next_url: str | None) -> bool:
    if not next_url:
        return False
    parsed_url = urlparse(next_url)
    return parsed_url.netloc == "" and parsed_url.scheme == ""


def _serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"])


def _generate_token(kind: str, user: User) -> str:
    return _serializer().dumps({"kind": kind, "user_id": user.id}, salt=f"{kind}-token")


def _read_token(kind: str, token: str, max_age_seconds: int) -> User | None:
    try:
        payload = _serializer().loads(token, salt=f"{kind}-token", max_age=max_age_seconds)
    except (BadSignature, SignatureExpired):
        return None
    user_id = payload.get("user_id")
    return db.session.get(User, user_id) if user_id else None


def _emit_local_link(kind: str, user: User, endpoint: str, token: str) -> None:
    link = url_for(endpoint, token=token, _external=True)
    current_app.logger.info("Local %s link for %s: %s", kind, user.username, link)


@auth_blueprint.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        next_url = request.args.get("next", "")

        user = User.query.filter_by(username=username).first()
        if user is not None and user.locked_until and user.locked_until > datetime.utcnow():
            flash("This account is temporarily locked. Please try again later.", "danger")
            return render_template("auth/login.html")

        if user is None or not user.check_password(password):
            if user is not None:
                user.failed_login_attempts += 1
                if user.failed_login_attempts >= current_app.config["MAX_LOGIN_ATTEMPTS"]:
                    lock_minutes = current_app.config["ACCOUNT_LOCK_MINUTES"]
                    user.locked_until = datetime.utcnow() + timedelta(minutes=lock_minutes)
                    user.failed_login_attempts = 0
                    flash(f"Account locked for {lock_minutes} minutes due to repeated failed attempts.", "danger")
                    log_audit("auth.account_locked", target_type="user", target_id=str(user.id))
                else:
                    log_audit("auth.login_failed", target_type="user", target_id=str(user.id))
                db.session.commit()
            flash("Invalid username or password.", "danger")
            return render_template("auth/login.html")

        if current_app.config["REQUIRE_EMAIL_VERIFICATION"] and not user.email_verified:
            flash("Please verify your email before signing in.", "warning")
            return redirect(url_for("auth.login"))

        login_user(user)
        user.failed_login_attempts = 0
        user.locked_until = None
        log_audit("auth.login", target_type="user", target_id=str(user.id))
        push_notification(user.id, "Sign in successful", "You signed in to your account.", "success")
        db.session.commit()
        if user.must_change_password:
            flash("Please change your password before continuing.", "warning")
            return redirect(url_for("auth.change_password"))

        if _is_safe_next_url(next_url):
            return redirect(next_url)
        return redirect(url_for("main.dashboard"))

    return render_template("auth/login.html")


@auth_blueprint.route("/register", methods=["GET", "POST"])
def register():
    project_config = ProjectConfig.get_or_create()
    if not project_config.allow_registration:
        flash("Registration is disabled for this project.", "warning")
        return redirect(url_for("auth.login"))

    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not username or not email or not password:
            flash("Username, email, and password are required.", "danger")
            return render_template("auth/register.html")

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template("auth/register.html")

        if User.query.filter_by(username=username).first():
            flash("Username already exists.", "danger")
            return render_template("auth/register.html")
        if User.query.filter_by(email=email).first():
            flash("Email already exists.", "danger")
            return render_template("auth/register.html")

        user = User(
            username=username,
            email=email,
            role="user",
            must_change_password=False,
            email_verified=not current_app.config["REQUIRE_EMAIL_VERIFICATION"],
        )
        user.set_password(password)
        db.session.add(user)
        db.session.flush()
        log_audit("auth.register", target_type="user", target_id=str(user.id))
        push_notification(user.id, "Welcome", "Your account was created successfully.", "success")
        db.session.commit()

        if current_app.config["REQUIRE_EMAIL_VERIFICATION"]:
            token = _generate_token("verify-email", user)
            _emit_local_link("verify email", user, "auth.verify_email", token)
            flash("Account created. Check server logs for your email verification link.", "info")
            return redirect(url_for("auth.login"))

        flash("Account created. Please sign in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html")


@auth_blueprint.route("/logout")
@login_required
def logout():
    log_audit("auth.logout", target_type="user", target_id=str(current_user.id))
    db.session.commit()
    logout_user()
    flash("You have been signed out.", "info")
    return redirect(url_for("main.landing"))


@auth_blueprint.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    if request.method == "POST":
        current_password = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not current_user.check_password(current_password):
            flash("Current password is incorrect.", "danger")
            return render_template("auth/change_password.html")

        if len(new_password) < 6:
            flash("New password must be at least 6 characters long.", "danger")
            return render_template("auth/change_password.html")

        if new_password != confirm_password:
            flash("New passwords do not match.", "danger")
            return render_template("auth/change_password.html")

        current_user.set_password(new_password)
        current_user.must_change_password = False
        log_audit("auth.password_changed", target_type="user", target_id=str(current_user.id))
        push_notification(current_user.id, "Password changed", "Your password was updated successfully.", "success")
        db.session.commit()
        flash("Password updated successfully.", "success")
        return redirect(url_for("main.dashboard"))

    return render_template("auth/change_password.html")


@auth_blueprint.route("/verify-email/<token>")
def verify_email(token: str):
    user = _read_token("verify-email", token, max_age_seconds=60 * 60 * 24)
    if user is None:
        flash("That verification link is invalid or expired.", "danger")
        return redirect(url_for("auth.login"))
    if user.email_verified:
        flash("Email is already verified.", "info")
        return redirect(url_for("auth.login"))

    user.email_verified = True
    log_audit("auth.email_verified", target_type="user", target_id=str(user.id))
    push_notification(user.id, "Email verified", "Your email address has been verified.", "success")
    db.session.commit()
    flash("Email verified. You can now sign in.", "success")
    return redirect(url_for("auth.login"))


@auth_blueprint.route("/resend-verification", methods=["POST"])
def resend_verification():
    email = request.form.get("email", "").strip().lower()
    user = User.query.filter_by(email=email).first() if email else None

    if user and current_app.config["REQUIRE_EMAIL_VERIFICATION"] and not user.email_verified:
        token = _generate_token("verify-email", user)
        _emit_local_link("verify email", user, "auth.verify_email", token)
        log_audit("auth.verification_resent", target_type="user", target_id=str(user.id))
        db.session.commit()

    flash("If the account exists, a verification link has been generated.", "info")
    return redirect(url_for("auth.login"))


@auth_blueprint.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if not current_app.config["ENABLE_PASSWORD_RESET"]:
        flash("Password reset is disabled.", "warning")
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = User.query.filter_by(email=email).first() if email else None

        if user:
            token = _generate_token("password-reset", user)
            _emit_local_link("password reset", user, "auth.reset_password", token)
            log_audit("auth.password_reset_requested", target_type="user", target_id=str(user.id))
            db.session.commit()

        flash("If the account exists, a password reset link has been generated.", "info")
        return redirect(url_for("auth.login"))

    return render_template("auth/forgot_password.html")


@auth_blueprint.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token: str):
    if not current_app.config["ENABLE_PASSWORD_RESET"]:
        flash("Password reset is disabled.", "warning")
        return redirect(url_for("auth.login"))

    user = _read_token("password-reset", token, max_age_seconds=60 * 60)
    if user is None:
        flash("That password reset link is invalid or expired.", "danger")
        return redirect(url_for("auth.forgot_password"))

    if request.method == "POST":
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")
        if len(new_password) < 6:
            flash("New password must be at least 6 characters long.", "danger")
            return render_template("auth/reset_password.html", token=token)
        if new_password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template("auth/reset_password.html", token=token)

        user.set_password(new_password)
        user.must_change_password = False
        log_audit("auth.password_reset_completed", target_type="user", target_id=str(user.id))
        push_notification(user.id, "Password reset", "Your password was reset successfully.", "success")
        db.session.commit()
        flash("Password reset complete. Please sign in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/reset_password.html", token=token)
