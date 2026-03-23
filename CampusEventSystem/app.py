import os

from flask import Flask
from flask_cors import CORS
from werkzeug.security import generate_password_hash

from extensions import db
from models import User, College, Category
from routes.auth import bp as auth_bp
from routes.settings import bp as settings_bp
from routes.users import bp as users_bp
from routes.activities import bp as activities_bp
from routes.messages import bp as messages_bp
from routes.stats import bp as stats_bp

app = Flask(__name__)
basedir = os.path.abspath(os.path.dirname(__file__))
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(basedir, "campus.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["UPLOAD_FOLDER"] = os.path.join(basedir, "static/uploads")
app.config["QR_FOLDER"] = os.path.join(basedir, "static/qrcodes")

db.init_app(app)
CORS(app)


# ================== 初始化逻辑 ==================
def init_system():
    if not os.path.exists(app.config["UPLOAD_FOLDER"]):
        os.makedirs(app.config["UPLOAD_FOLDER"])
    if not os.path.exists(app.config["QR_FOLDER"]):
        os.makedirs(app.config["QR_FOLDER"])

    with app.app_context():
        db.create_all()

        # 1. 初始化管理员 (加密密码)
        if not User.query.filter_by(username="admin").first():
            print(">>> 正在初始化管理员...")
            hashed_pw = generate_password_hash("123")
            admin = User(
                username="admin",
                password=hashed_pw,
                name="超级管理员",
                role="super_admin",
                college="系统管理部",
                class_name="系统管理部办公室",
            )
            db.session.add(admin)
            db.session.commit()

        # 2. 初始化默认学院
        if College.query.count() == 0:
            default_colleges = ["计算机学院", "艺术学院", "外国语学院", "经管学院"]
            for c in default_colleges:
                db.session.add(College(name=c))
            db.session.commit()

        # 3. 初始化默认分类
        if Category.query.count() == 0:
            default_cats = ["学术讲座", "文艺演出", "体育竞技", "志愿服务", "社团招新"]
            for c in default_cats:
                db.session.add(Category(name=c))
            db.session.commit()


def register_blueprints(flask_app: Flask):
    flask_app.register_blueprint(auth_bp)
    flask_app.register_blueprint(settings_bp)
    flask_app.register_blueprint(users_bp)
    flask_app.register_blueprint(activities_bp)
    flask_app.register_blueprint(messages_bp)
    flask_app.register_blueprint(stats_bp)


register_blueprints(app)


if __name__ == "__main__":
    init_system()
    app.run(debug=True, port=5000)
