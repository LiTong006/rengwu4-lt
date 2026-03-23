import csv
import io
import os
import secrets
from datetime import datetime, timedelta

import qrcode
from flask import Blueprint, request, current_app, make_response

from api_utils import api_ok, api_err
from extensions import db
from models import Activity, User, Registration, Comment, Message

bp = Blueprint("activities", __name__)


# ================== 活动管理 API ==================
@bp.route("/api/activities", methods=["GET", "POST"])
def handle_activities():
    # --- POST: 发布 ---
    if request.method == "POST":
        data = request.form
        file = request.files.get("poster")
        poster_path = ""
        if file:
            filename = f"poster_{datetime.now().timestamp()}_{file.filename}"
            file.save(os.path.join(current_app.config["UPLOAD_FOLDER"], filename))
            poster_path = f"/static/uploads/{filename}"
        allow_cancel_val = data.get("allow_cancel") == "true"
        new_act = Activity(
            title=data["title"],
            category=data["category"],
            time=data["time"],
            end_time=data.get("end_time"),
            location=data["location"],
            description=data["description"],
            organizer_id=data["organizer_id"],
            max_people=data.get("max_people"),
            poster_url=poster_path,
            status=0,
            level=data.get("level", "college"),
            apply_type=data.get("apply_type", "instant"),
            allow_cancel=allow_cancel_val,
        )
        db.session.add(new_act)
        db.session.commit()
        return api_ok(None, "已提交，等待审核")

    # --- GET: 列表 ---
    status = request.args.get("status")  # '0' / '1' / None
    keyword = request.args.get("keyword", "").strip()
    requester_id = request.args.get("requester_id")
    category = request.args.get("category")

    filter_college = request.args.get("filter_college", "").strip()
    filter_class = request.args.get("filter_class", "").strip()

    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 8, type=int)

    # 统一 Join 一次，避免重复 join 导致过滤失效
    query = Activity.query.join(User, Activity.organizer_id == User.id)

    # 基础过滤：关键词 / 分类
    if keyword:
        query = query.filter(
            db.or_(
                Activity.title.contains(keyword),
                Activity.location.contains(keyword),
                User.college.contains(keyword),
                User.name.contains(keyword),
            )
        )
    if category:
        query = query.filter(Activity.category == category)

    # 学院 / 班级筛选
    if filter_college:
        query = query.filter(User.college == filter_college)
    if filter_class:
        query = query.filter(User.class_name == filter_class)

    # 前台
    if not requester_id:
        query = query.filter(Activity.status == 1)
        pagination = query.order_by(Activity.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        return api_ok(
            {
                "items": [a.to_dict() for a in pagination.items],
                "total_pages": pagination.pages or 1,
                "total": pagination.total,
            }
        )

    # 后台
    user = User.query.get(requester_id)
    if not user:
        return api_ok({"items": [], "total_pages": 1, "total": 0})

    if status == "0":
        query = query.filter(Activity.status == 0)

        if user.role == "super_admin":
            pass
        elif user.role == "school_admin":
            query = query.filter(Activity.level == "school")
        elif user.role == "college_admin":
            query = query.filter(User.college == user.college).filter(
                Activity.level == "college"
            )
        else:
            query = query.filter(Activity.organizer_id == user.id)

    elif status == "1":
        query = query.filter(Activity.status == 1)

    else:
        if user.role in ["super_admin", "school_admin"]:
            pass
        elif user.role == "college_admin":
            query = query.filter(User.college == user.college)
        else:
            query = query.filter(Activity.organizer_id == user.id)

    pagination = query.order_by(Activity.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return api_ok(
        {
            "items": [a.to_dict() for a in pagination.items],
            "total_pages": pagination.pages or 1,
            "total": pagination.total,
        }
    )


# ================== 审批接口 ==================
@bp.route("/api/activity/approve", methods=["POST"])
def approve_activity():
    data = request.json
    act_id = data.get("id")
    new_status = int(data.get("status"))

    requester_id = data.get("requester_id")
    if not requester_id:
        return api_err("未授权：无法识别操作人", 403)

    operator = User.query.get(requester_id)
    if not operator:
        return api_err("用户不存在", 403)

    allowed_roles = ["college_admin", "school_admin", "super_admin"]
    if operator.role not in allowed_roles:
        return api_err("权限不足：发起人无法审批活动", 403)

    act = Activity.query.get(act_id)
    if not act:
        return api_err("活动不存在", 404)

    if operator.role == "college_admin":
        if act.level == "school":
            return api_err("权限不足：院管无法审批校级活动", 403)
        if act.organizer.college != operator.college:
            return api_err("权限不足：只能审批本院活动", 403)

    act.status = new_status

    # 生成/清空签到 Token + 二维码
    if new_status == 1:
        token = secrets.token_urlsafe(32)
        act.checkin_token = token
        act.checkin_expire = datetime.now() + timedelta(hours=3)

        img = qrcode.make(f"CHECKIN:{token}")
        img.save(os.path.join(current_app.config["QR_FOLDER"], f"act_{act.id}.png"))
    else:
        act.checkin_token = None
        act.checkin_expire = None

    db.session.commit()
    return api_ok(None, "操作成功")


@bp.route("/api/activities/hot")
def get_hot_activities():
    rows = (
        db.session.query(Activity, db.func.count(Registration.id).label("reg_count"))
        .outerjoin(Registration, Registration.activity_id == Activity.id)
        .filter(Activity.status == 1)
        .group_by(Activity.id)
        .order_by(db.desc("reg_count"))
        .limit(5)
        .all()
    )
    res = []
    for act, cnt in rows:
        d = act.to_dict()
        d["reg_count"] = cnt
        res.append(d)
    return api_ok(res)


# ================== 报名与签到 API ==================
@bp.route("/api/register_activity", methods=["POST"])
def register_activity():
    user_id = request.form.get("user_id")
    activity_id = request.form.get("activity_id")
    act = Activity.query.get(activity_id)

    if not act:
        return api_err("活动不存在", 404)

    if Registration.query.filter_by(user_id=user_id, activity_id=activity_id).first():
        return api_err("已报名", 400)

    init_status = "approved" if act.apply_type == "instant" else "pending"

    file_path = ""
    if act.apply_type == "file":
        file = request.files.get("apply_file")
        if not file:
            return api_err("需上传文件", 400)
        filename = f"reg_{user_id}_{int(datetime.now().timestamp())}_{file.filename}"
        file.save(os.path.join(current_app.config["UPLOAD_FOLDER"], filename))
        file_path = f"/static/uploads/{filename}"

    if init_status == "approved" and act.max_people:
        count = Registration.query.filter_by(
            activity_id=activity_id, status="approved"
        ).count()
        if count >= act.max_people:
            return api_err("名额已满", 400)

    reg = Registration(
        user_id=user_id, activity_id=activity_id, status=init_status, file_url=file_path
    )
    db.session.add(reg)
    db.session.commit()
    return api_ok(None, "报名成功" if init_status == "approved" else "已提交申请，请等待录取")


@bp.route("/api/activity/registrations")
def get_activity_regs():
    activity_id = request.args.get("activity_id", type=int)
    if not activity_id:
        return api_ok([])
    regs = Registration.query.filter_by(activity_id=activity_id).all()
    return api_ok([r.to_dict() for r in regs])


@bp.route("/api/registration/audit", methods=["POST"])
def audit_registration():
    data = request.json
    reg_id = data.get("reg_id")
    action = data.get("action")

    reg = Registration.query.get(reg_id)
    if not reg:
        return api_err("报名记录不存在", 404)

    if action == "approve":
        act = Activity.query.get(reg.activity_id)
        curr = Registration.query.filter_by(
            activity_id=act.id, status="approved"
        ).count()
        if act.max_people and curr >= act.max_people:
            return api_err("名额已满，无法录取", 400)
        reg.status = "approved"
        db.session.add(
            Message(user_id=reg.user_id, content=f"恭喜，您报名的活动《{act.title}》已被录取！")
        )
    else:
        reg.status = "rejected"
        act = Activity.query.get(reg.activity_id)
        db.session.add(
            Message(
                user_id=reg.user_id,
                content=f"很遗憾，您报名的活动《{act.title}》未能通过审核。",
            )
        )

    db.session.commit()
    return api_ok(None, "操作成功")


@bp.route("/api/cancel_registration", methods=["POST"])
def cancel_registration():
    data = request.json
    user_id = data.get("user_id")
    act_id = data.get("activity_id")

    reg = Registration.query.filter_by(user_id=user_id, activity_id=act_id).first()
    if not reg:
        return api_err("未找到报名记录", 404)

    act = Activity.query.get(act_id)
    if reg.status == "approved" and not act.allow_cancel:
        return api_err("该活动录取后不允许取消报名，请联系发起人", 403)

    db.session.delete(reg)
    db.session.commit()
    return api_ok(None, "已取消报名")


@bp.route("/api/my_registrations")
def my_registrations():
    user_id = request.args.get("user_id")
    regs = Registration.query.filter_by(user_id=user_id).all()
    return api_ok(
        [
            {
                "id": r.id,
                "activity_title": r.activity.title,
                "activity_time": r.activity.time,
                "location": r.activity.location,
                "has_checked_in": r.has_checked_in,
                "activity_id": r.activity.id,
                "allow_cancel": r.activity.allow_cancel,
                "status": r.status,
            }
            for r in regs
        ]
    )


@bp.route("/api/checkin", methods=["POST"])
def checkin():
    data = request.json or {}
    user_id = data.get("user_id")
    checkin_code = data.get("checkin_code")

    if not user_id or not checkin_code:
        return api_err("参数缺失", 400)

    if not isinstance(checkin_code, str) or not checkin_code.startswith("CHECKIN:"):
        return api_err("无效二维码", 400)

    token = checkin_code.split(":", 1)[1].strip()
    if not token:
        return api_err("无效二维码", 400)

    act = Activity.query.filter_by(checkin_token=token).first()
    if not act:
        return api_err("无效二维码", 400)

    if act.checkin_expire and datetime.now() > act.checkin_expire:
        return api_err("二维码已过期", 400)

    reg = Registration.query.filter_by(
        user_id=user_id, activity_id=act.id, status="approved"
    ).first()

    if reg and not reg.has_checked_in:
        reg.has_checked_in = True
        reg.check_in_time = datetime.now()
        db.session.commit()
        return api_ok(None, "签到成功")

    return api_err("无效、未录取或已签到", 400)


@bp.route("/api/checkin/manual", methods=["POST"])
def manual_checkin():
    data = request.get_json() or {}
    requester_id = data.get("requester_id")
    reg_id = data.get("reg_id")

    if not requester_id or not reg_id:
        return api_err("参数缺失", 400)

    operator = User.query.get(requester_id)
    if not operator:
        return api_err("操作者不存在", 404)

    reg = Registration.query.get(reg_id)
    if not reg:
        return api_err("报名记录不存在", 404)

    act = Activity.query.get(reg.activity_id)
    if not act:
        return api_err("活动不存在", 404)

    allow_roles = ["super_admin", "school_admin", "college_admin"]
    if (operator.role not in allow_roles) and (act.organizer_id != operator.id):
        return api_err("无权限操作该活动", 403)

    if reg.status != "approved":
        return api_err("该学生当前未处于“已录取”状态，不能签到", 400)

    if reg.has_checked_in:
        return api_ok(None, "该学生已签到")

    reg.has_checked_in = True
    reg.check_in_time = datetime.now()
    db.session.commit()

    return api_ok(None, "手动签到成功")


@bp.route("/api/export_registrations")
def export_registrations():
    act_id = request.args.get("activity_id")
    regs = Registration.query.filter_by(activity_id=act_id).all()
    si = io.StringIO()
    cw = csv.writer(si)
    cw.writerow(["用户", "姓名", "学院", "签到状态", "签到时间"])
    for r in regs:
        t = r.check_in_time.strftime("%Y-%m-%d %H:%M") if r.check_in_time else "-"
        cw.writerow([r.user.username, r.user.name, r.user.college, "已签到" if r.has_checked_in else "未签到", t])
    output = make_response(si.getvalue())
    output.headers["Content-Disposition"] = f"attachment; filename=list_{act_id}.csv"
    output.headers["Content-type"] = "text/csv"
    output.data = output.data.decode("utf-8").encode("utf-8-sig")
    return output


@bp.route("/api/activities/<int:act_id>", methods=["DELETE"])
def delete_activity_api(act_id):
    act = Activity.query.get(act_id)
    if not act:
        return api_err("活动不存在", 404)

    try:
        Registration.query.filter_by(activity_id=act_id).delete()
        Comment.query.filter_by(activity_id=act_id).delete()
        db.session.delete(act)
        db.session.commit()
        return api_ok(None, "活动已删除")
    except Exception as e:
        db.session.rollback()
        print(f"Delete Error: {e}")
        return api_err("删除失败，服务器错误", 500)


# ================== 评论 ==================
@bp.route("/api/comments")
def get_comments():
    act_id = request.args.get("activity_id")
    comments = (
        Comment.query.filter_by(activity_id=act_id)
        .order_by(Comment.create_time.desc())
        .all()
    )
    return api_ok([{"user_name": c.user.name, "content": c.content, "rating": c.rating} for c in comments])


@bp.route("/api/comment", methods=["POST"])
def post_comment():
    data = request.json
    db.session.add(
        Comment(
            user_id=data["user_id"],
            activity_id=data["activity_id"],
            content=data["content"],
            rating=data["rating"],
        )
    )
    db.session.commit()
    return api_ok(None, "操作成功")
