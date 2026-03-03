from __future__ import annotations

from flask_login import current_user

from app.extensions import db
from app.models import AuditLog


def log_audit(
    action: str,
    *,
    target_type: str | None = None,
    target_id: str | None = None,
    details: str | None = None,
) -> None:
    actor_user_id = None
    if getattr(current_user, "is_authenticated", False):
        actor_user_id = current_user.id

    entry = AuditLog(
        actor_user_id=actor_user_id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        details=details,
    )
    db.session.add(entry)
