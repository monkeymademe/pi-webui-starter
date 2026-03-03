from app.extensions import db
from app.models import Notification


def push_notification(user_id: int, title: str, message: str, level: str = "info") -> None:
    notification = Notification(user_id=user_id, title=title, message=message, level=level)
    db.session.add(notification)
