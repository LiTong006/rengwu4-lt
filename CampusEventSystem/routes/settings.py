from flask import Blueprint, request

from extensions import db
from models import College, Category, ClassInfo
from api_utils import api_ok, api_err

bp = Blueprint("settings", __name__)


# ================== 基础数据设置 API (学院/分类) ==================
@bp.route("/api/settings/data", methods=["GET"])
def get_settings_data():
    colleges = [{"id": c.id, "name": c.name} for c in College.query.order_by(College.id.asc()).all()]
    categories = [c.name for c in Category.query.all()]

    # 按学院分组返回班级（前端最省事）
    classes_by_college = {}
    for cls in ClassInfo.query.all():
        classes_by_college.setdefault(cls.college_id, []).append(cls.name)

    return api_ok(
        {
            "colleges": colleges,
            "categories": categories,
            "classes_by_college": classes_by_college,
        }
    )


@bp.route("/api/settings/class", methods=["POST", "DELETE"])
def manage_class():
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        name = (data.get("name") or "").strip()
        college_id = data.get("college_id")

        if not name or not college_id:
            return api_err("参数缺失：name 或 college_id", 400)

        exist = ClassInfo.query.filter_by(college_id=college_id, name=name).first()
        if exist:
            return api_err("该学院下班级已存在", 400)

        db.session.add(ClassInfo(name=name, college_id=college_id))
        db.session.commit()
        return api_ok(None, "添加成功")

    # DELETE
    college_id = request.args.get("college_id", type=int)
    name = (request.args.get("name") or "").strip()
    if not college_id or not name:
        return api_err("参数缺失：name 或 college_id", 400)

    ClassInfo.query.filter_by(college_id=college_id, name=name).delete()
    db.session.commit()
    return api_ok(None, "删除成功")


@bp.route("/api/settings/college", methods=["POST", "DELETE"])
def manage_college():
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        name = (data.get("name") or "").strip()
        if not name:
            return api_err("学院名称不能为空", 400)

        if not College.query.filter_by(name=name).first():
            db.session.add(College(name=name))
        db.session.commit()
        return api_ok(None, "添加成功")

    # DELETE
    name = (request.args.get("name") or "").strip()
    if not name:
        return api_err("学院名称不能为空", 400)

    College.query.filter_by(name=name).delete()
    db.session.commit()
    return api_ok(None, "删除成功")


@bp.route("/api/settings/category", methods=["POST", "DELETE"])
def manage_category():
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        name = (data.get("name") or "").strip()
        if not name:
            return api_err("分类名称不能为空", 400)

        if not Category.query.filter_by(name=name).first():
            db.session.add(Category(name=name))
        db.session.commit()
        return api_ok(None, "添加成功")

    # DELETE
    name = (request.args.get("name") or "").strip()
    if not name:
        return api_err("分类名称不能为空", 400)

    Category.query.filter_by(name=name).delete()
    db.session.commit()
    return api_ok(None, "删除成功")
