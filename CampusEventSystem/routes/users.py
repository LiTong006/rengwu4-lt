from flask import Blueprint, request

from extensions import db
from models import User
from api_utils import api_ok, api_err

bp = Blueprint("users", __name__)


# ================== 用户管理 API ==================
@bp.route("/api/users", methods=["GET"])
def get_users():
    requester_id = request.args.get("requester_id")
    if not requester_id:
        return api_ok({"items": [], "total_pages": 1, "total": 0})

    operator = User.query.get(requester_id)
    if not operator:
        return api_ok({"items": [], "total_pages": 1, "total": 0})

    # 分页 + 搜索参数
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 10, type=int)
    keyword = request.args.get("keyword", "").strip()

    # 【新增】筛选参数
    filter_college = request.args.get("filter_college", "").strip()
    filter_class = request.args.get("filter_class", "").strip()

    query = User.query

    # === 权限判断 (保持不变) ===
    if operator.role == "super_admin":
        pass
    elif operator.role == "school_admin":
        query = query.filter(User.role != "super_admin")
    elif operator.role == "college_admin":
        query = query.filter_by(college=operator.college).filter(
            User.role.in_(["student", "organizer"])
        )
    else:
        return api_ok({"items": [], "total_pages": 1, "total": 0})  # 无权查看

    # === 筛选逻辑 ===
    if keyword:
        query = query.filter(db.or_(User.username.contains(keyword), User.name.contains(keyword)))

    # 【新增】学院和班级筛选
    if filter_college:
        query = query.filter(User.college == filter_college)
    if filter_class:
        query = query.filter(User.class_name == filter_class)

    pagination = query.order_by(User.id.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    items = [u.to_dict() for u in pagination.items]
    total_pages = pagination.pages or 1

    return api_ok({"items": items, "total_pages": total_pages, "total": pagination.total})


@bp.route("/api/users/<int:user_id>", methods=["PUT"])
def update_user(user_id):
    data = request.json
    user = User.query.get(user_id)
    if user:
        if user.username == "admin":
            return api_err("无法修改超管", 403)
        if "role" in data:
            user.role = data["role"]
        if "college" in data:
            user.college = data["college"]
        db.session.commit()
        return api_ok(None, "更新成功")
    return api_err("用户不存在", 404)


@bp.route("/api/users/<int:user_id>", methods=["DELETE"])
def delete_user(user_id):
    user = User.query.get(user_id)
    if user:
        if user.username == "admin":
            return api_err("无法删除超管", 403)
        db.session.delete(user)
        db.session.commit()
        return api_ok(None, "删除成功")
    return api_err("用户不存在", 404)
