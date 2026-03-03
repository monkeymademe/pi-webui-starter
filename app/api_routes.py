from flask import Blueprint, jsonify
from flask_login import current_user, login_required


api_blueprint = Blueprint("api", __name__, url_prefix="/api")


@api_blueprint.route("/me")
@login_required
def me():
    return jsonify(
        {
            "id": current_user.id,
            "username": current_user.username,
            "email": current_user.email,
            "role": current_user.role,
            "email_verified": current_user.email_verified,
        }
    )
