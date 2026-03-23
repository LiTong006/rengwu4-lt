from flask import Blueprint, request, render_template
from werkzeug.security import generate_password_hash, check_password_hash

from extensions import db
from models import User
from api_utils import api_ok, api_err

bp = Blueprint("auth", __name__)


# ================== 页面路由 ==================
@bp.route("/")
def index_page():
    return render_template("index.html")


@bp.route("/login")
def login_page():
    return render_template("login.html")


@bp.route("/dashboard")
def dashboard_page():
    return render_template("dashboard.html")


# ================== 用户认证 API ==================
@bp.route("/api/login", methods=["POST"])
def login():
    data = request.json
    user = User.query.filter_by(username=data.get("username")).first()

    # 关键修改：使用 check_password_hash 进行解密对比
    if user and check_password_hash(user.password, data.get("password")):
        return api_ok(user.to_dict(), "登录成功")

    return api_err("用户名或密码错误", 401)


@bp.route("/api/register", methods=["POST"])
def register():
    data = request.json
    if User.query.filter_by(username=data["username"]).first():
        return api_err("用户已存在", 400)

    # 关键修改：注册时加密密码
    hashed_pw = generate_password_hash(data["password"])
    raw_college = data.get("college")
    college_name = ""
    if isinstance(raw_college, dict):
        college_name = raw_college.get("name", "")
    else:
        college_name = raw_college
    new_user = User(
        username=data["username"],
        password=hashed_pw,
        name=data["name"],
        role=data.get("role", "student"),
        college=college_name,
        class_name=data.get("class_name"),  # 获取班级
        student_id=data.get("student_id"),
    )
    db.session.add(new_user)
    db.session.commit()
    return api_ok(None, "注册成功")
