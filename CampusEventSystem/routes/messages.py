from flask import Blueprint, request

from api_utils import api_ok
from extensions import db
from models import Message

bp = Blueprint("messages", __name__)


@bp.route("/api/messages")
def get_messages():
    user_id = request.args.get("user_id")
    msgs = Message.query.filter_by(user_id=user_id).order_by(Message.create_time.desc()).all()
    return api_ok([m.to_dict() for m in msgs])


@bp.route("/api/messages/read", methods=["POST"])
def read_message():
    data = request.json
    Message.query.filter_by(user_id=data["user_id"], is_read=False).update({"is_read": True})
    db.session.commit()
    return api_ok(None, "操作成功")
