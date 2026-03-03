from copy import deepcopy
from datetime import UTC, datetime
import json
from pathlib import Path
from time import time
from uuid import uuid4

from flask import Blueprint, Response, current_app, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from werkzeug.utils import secure_filename

from app.audit import log_audit
from app.authz import admin_required
from app.data.dashboard_data import DASHBOARD_DATA
from app.extensions import db
from app.models import AuditLog, Notification, ProjectConfig, User
from app.notifications import push_notification


main_blueprint = Blueprint("main", __name__)
ALLOWED_AVATAR_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}


def _to_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on"}
    return bool(value)


@main_blueprint.route("/health")
def health():
    return jsonify({"status": "ok", "time": datetime.now(UTC).isoformat()}), 200


@main_blueprint.route("/")
def landing():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    project_config = ProjectConfig.get_or_create()
    return render_template("landing.html", project_config=project_config)


@main_blueprint.route("/dashboard")
@login_required
def dashboard():
    dashboard_data = deepcopy(DASHBOARD_DATA)
    project_config = ProjectConfig.get_or_create()
    dashboard_data["app"]["brand"] = project_config.title
    dashboard_data["app"]["account_name"] = current_user.username
    return render_template("index.html", dashboard=dashboard_data, project_config=project_config, active_page="dashboard")


@main_blueprint.route("/config", methods=["GET", "POST"])
@login_required
@admin_required
def project_config():
    config_model = ProjectConfig.get_or_create()

    if request.method == "POST":
        config_model.title = request.form.get("title", "").strip() or config_model.title
        config_model.description = request.form.get("description", "").strip() or config_model.description
        config_model.owner = request.form.get("owner", "").strip() or config_model.owner
        config_model.allow_registration = request.form.get("allow_registration") == "on"
        log_audit("project_config.updated", target_type="project_config", target_id=str(config_model.id))
        push_notification(current_user.id, "Config updated", "Project configuration was saved.", "success")
        db.session.commit()
        flash("Project configuration saved.", "success")
        return redirect(url_for("main.project_config"))

    return render_template("config.html", project_config=config_model, active_page="config")


@main_blueprint.route("/config/users", methods=["GET", "POST"])
@login_required
@admin_required
def user_management():
    if request.method == "POST":
        action = request.form.get("action", "")

        if action == "create":
            username = request.form.get("username", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            role = request.form.get("role", "user").strip()

            if role not in {"admin", "user"}:
                flash("Invalid role selected.", "danger")
                return redirect(url_for("main.user_management"))
            if len(username) < 3:
                flash("Username must be at least 3 characters.", "danger")
                return redirect(url_for("main.user_management"))
            if len(password) < 6:
                flash("Password must be at least 6 characters.", "danger")
                return redirect(url_for("main.user_management"))
            if User.query.filter_by(username=username).first():
                flash("Username already exists.", "danger")
                return redirect(url_for("main.user_management"))
            if email and User.query.filter_by(email=email).first():
                flash("Email already exists.", "danger")
                return redirect(url_for("main.user_management"))

            user = User(username=username, email=email or None, role=role, must_change_password=True)
            user.set_password(password)
            db.session.add(user)
            db.session.flush()
            log_audit("user.created", target_type="user", target_id=str(user.id), details=f"username={username}, role={role}")
            push_notification(current_user.id, "User created", f"Created user '{username}'.", "success")
            db.session.commit()
            flash(f"User '{username}' created.", "success")
            return redirect(url_for("main.user_management"))

        if action == "set_role":
            user_id = request.form.get("user_id", type=int)
            role = request.form.get("role", "user").strip()
            target_user = db.session.get(User, user_id) if user_id else None

            if target_user is None:
                flash("User not found.", "danger")
                return redirect(url_for("main.user_management"))
            if role not in {"admin", "user"}:
                flash("Invalid role selected.", "danger")
                return redirect(url_for("main.user_management"))
            if target_user.id == current_user.id and current_user.is_admin:
                flash("You cannot change your own role while signed in as admin.", "danger")
                return redirect(url_for("main.user_management"))
            if target_user.role == "admin" and role != "admin":
                admin_count = User.query.filter_by(role="admin").count()
                if admin_count <= 1:
                    flash("At least one admin account is required.", "danger")
                    return redirect(url_for("main.user_management"))

            target_user.role = role
            log_audit("user.role_updated", target_type="user", target_id=str(target_user.id), details=f"role={role}")
            push_notification(current_user.id, "Role updated", f"Updated role for '{target_user.username}' to '{role}'.", "info")
            push_notification(target_user.id, "Role changed", f"Your account role is now '{role}'.", "warning")
            db.session.commit()
            flash(f"Role updated for '{target_user.username}'.", "success")
            return redirect(url_for("main.user_management"))

        if action == "delete":
            user_id = request.form.get("user_id", type=int)
            target_user = db.session.get(User, user_id) if user_id else None

            if target_user is None:
                flash("User not found.", "danger")
                return redirect(url_for("main.user_management"))
            if target_user.id == current_user.id:
                flash("You cannot delete your own account.", "danger")
                return redirect(url_for("main.user_management"))
            if target_user.role == "admin":
                admin_count = User.query.filter_by(role="admin").count()
                if admin_count <= 1:
                    flash("At least one admin account is required.", "danger")
                    return redirect(url_for("main.user_management"))

            log_audit("user.deleted", target_type="user", target_id=str(target_user.id), details=f"username={target_user.username}")
            push_notification(current_user.id, "User deleted", f"Deleted user '{target_user.username}'.", "warning")
            db.session.delete(target_user)
            db.session.commit()
            flash(f"User '{target_user.username}' deleted.", "success")
            return redirect(url_for("main.user_management"))

    users = User.query.order_by(User.created_at.desc()).all()
    return render_template("users.html", users=users, active_page="config")


@main_blueprint.route("/users")
@login_required
@admin_required
def users_legacy_redirect():
    return redirect(url_for("main.user_management"))


@main_blueprint.route("/config/audit")
@login_required
@admin_required
def audit_logs():
    logs = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(200).all()
    return render_template("audit_logs.html", logs=logs, active_page="config")


@main_blueprint.route("/config/export")
@login_required
@admin_required
def export_config():
    config_model = ProjectConfig.get_or_create()
    payload = {
        "title": config_model.title,
        "description": config_model.description,
        "owner": config_model.owner,
        "allow_registration": config_model.allow_registration,
    }
    log_audit("project_config.exported", target_type="project_config", target_id=str(config_model.id))
    push_notification(current_user.id, "Config exported", "Configuration exported as JSON.", "info")
    db.session.commit()
    return Response(
        json.dumps(payload, indent=2),
        mimetype="application/json",
        headers={"Content-Disposition": "attachment; filename=project-config.json"},
    )


@main_blueprint.route("/config/import", methods=["POST"])
@login_required
@admin_required
def import_config():
    file = request.files.get("config_file")
    if file is None or not file.filename:
        flash("Choose a JSON configuration file to import.", "danger")
        return redirect(url_for("main.project_config"))

    try:
        payload = json.load(file)
    except Exception:
        flash("Invalid JSON file.", "danger")
        return redirect(url_for("main.project_config"))

    config_model = ProjectConfig.get_or_create()
    title = payload.get("title", config_model.title)
    description = payload.get("description", config_model.description)
    owner = payload.get("owner", config_model.owner)
    allow_registration = payload.get("allow_registration", config_model.allow_registration)

    config_model.title = str(title).strip() or config_model.title
    config_model.description = str(description).strip() or config_model.description
    config_model.owner = str(owner).strip() or config_model.owner
    config_model.allow_registration = _to_bool(allow_registration)

    log_audit("project_config.imported", target_type="project_config", target_id=str(config_model.id))
    push_notification(current_user.id, "Config imported", "Configuration imported from JSON.", "success")
    db.session.commit()
    flash("Configuration imported successfully.", "success")
    return redirect(url_for("main.project_config"))


@main_blueprint.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        action = request.form.get("action", "")

        if action == "update_info":
            full_name = request.form.get("full_name", "").strip()
            email = request.form.get("email", "").strip().lower()

            if not email:
                flash("Email is required.", "danger")
                return redirect(url_for("main.profile"))

            existing_user = User.query.filter(User.email == email, User.id != current_user.id).first()
            if existing_user is not None:
                flash("Email is already in use.", "danger")
                return redirect(url_for("main.profile"))

            current_user.full_name = full_name or None
            current_user.email = email
            log_audit("profile.updated", target_type="user", target_id=str(current_user.id))
            push_notification(current_user.id, "Profile updated", "Your profile information was saved.", "success")
            db.session.commit()
            flash("Profile information updated.", "success")
            return redirect(url_for("main.profile"))

        if action == "change_password":
            current_password = request.form.get("current_password", "")
            new_password = request.form.get("new_password", "")
            confirm_password = request.form.get("confirm_password", "")

            if not current_user.check_password(current_password):
                flash("Current password is incorrect.", "danger")
                return redirect(url_for("main.profile"))

            if len(new_password) < 6:
                flash("New password must be at least 6 characters long.", "danger")
                return redirect(url_for("main.profile"))

            if new_password != confirm_password:
                flash("New passwords do not match.", "danger")
                return redirect(url_for("main.profile"))

            current_user.set_password(new_password)
            current_user.must_change_password = False
            log_audit("profile.password_changed", target_type="user", target_id=str(current_user.id))
            push_notification(current_user.id, "Password changed", "Your password was updated.", "success")
            db.session.commit()
            flash("Password updated successfully.", "success")
            return redirect(url_for("main.profile"))

        if action == "upload_avatar":
            avatar_file = request.files.get("avatar")
            if avatar_file is None or not avatar_file.filename:
                flash("Please choose an avatar image file.", "danger")
                return redirect(url_for("main.profile"))

            file_name = secure_filename(avatar_file.filename)
            extension = Path(file_name).suffix.lower().lstrip(".")
            if extension not in ALLOWED_AVATAR_EXTENSIONS:
                flash("Invalid image format. Use png, jpg, jpeg, gif, or webp.", "danger")
                return redirect(url_for("main.profile"))

            avatar_basename = f"user-{current_user.id}-{int(time())}-{uuid4().hex[:8]}.{extension}"
            upload_folder = Path(current_app.config["AVATAR_UPLOAD_FOLDER"])
            upload_folder.mkdir(parents=True, exist_ok=True)
            avatar_path = upload_folder / avatar_basename
            avatar_file.save(avatar_path)

            if current_user.avatar_filename:
                old_avatar_path = upload_folder / current_user.avatar_filename
                if old_avatar_path.exists():
                    old_avatar_path.unlink()

            current_user.avatar_filename = avatar_basename
            log_audit("profile.avatar_uploaded", target_type="user", target_id=str(current_user.id))
            push_notification(current_user.id, "Avatar updated", "Your avatar image was updated.", "success")
            db.session.commit()
            flash("Avatar uploaded.", "success")
            return redirect(url_for("main.profile"))

    return render_template("profile.html", active_page="profile")


@main_blueprint.route("/notifications", methods=["GET", "POST"])
@login_required
def notifications():
    if request.method == "POST":
        action = request.form.get("action", "")
        if action == "mark_all_read":
            Notification.query.filter_by(user_id=current_user.id, is_read=False).update({"is_read": True})
            db.session.commit()
            flash("All notifications marked as read.", "success")
            return redirect(url_for("main.notifications"))

        if action == "mark_read":
            notification_id = request.form.get("notification_id", type=int)
            notification = db.session.get(Notification, notification_id) if notification_id else None
            if notification and notification.user_id == current_user.id:
                notification.is_read = True
                db.session.commit()
            return redirect(url_for("main.notifications"))

    items = (
        Notification.query.filter_by(user_id=current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(200)
        .all()
    )
    return render_template("notifications.html", notifications=items, active_page="notifications")
