from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db


# --- 1. 用户模型 ---
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, index=True)
    email = db.Column(db.String(120), unique=True, index=True)
    password_hash = db.Column(db.String(128))
    # 角色: user(普通用户), staff(工作人员), admin(管理员)
    role = db.Column(db.String(20), default='user')

    # 扩展信息
    phone = db.Column(db.String(20))
    housing_condition = db.Column(db.Text)  # 住房情况
    credit_score = db.Column(db.Integer, default=100)  # 信用分

    # 关系定义
    applications = db.relationship('Adoption', backref='applicant', lazy='dynamic')
    donations = db.relationship('Donation', backref='donor', lazy='dynamic')
    # 这里增加了 posts 关系，方便查询用户发布的文章
    posts = db.relationship('Post', backref='author', lazy='dynamic')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self):
        return self.role == 'admin'


# --- 2. 动物模型 ---
class Animal(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64))
    species = db.Column(db.String(20))  # cat, dog, other
    age = db.Column(db.String(20))
    gender = db.Column(db.String(10))
    description = db.Column(db.Text)
    image_file = db.Column(db.String(100), default='default.jpg')

    # 状态: rescue(救助中), adoptable(待领养), adopted(已领养)
    status = db.Column(db.String(20), default='rescue')
    health_status = db.Column(db.String(100), default='健康')

    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# --- 3. 领养申请模型 ---
class Adoption(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    animal_id = db.Column(db.Integer, db.ForeignKey('animal.id'))
    animal = db.relationship('Animal')

    reason = db.Column(db.Text)

    # 状态: submitted(提交), approved(通过), rejected(驳回)
    status = db.Column(db.String(20), default='submitted')
    apply_time = db.Column(db.DateTime, default=datetime.utcnow)


# --- 4. 捐赠模型 ---
class Donation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    amount = db.Column(db.Float, default=0.0)
    type = db.Column(db.String(20), default='money')  # money, goods
    message = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# --- 5. 资讯/公告模型 (此前缺失的部分) ---
class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    content = db.Column(db.Text, nullable=False)
    # 类型：news(公告), story(领养故事), tips(养宠知识)
    category = db.Column(db.String(20), default='news')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # 关联作者
    author_id = db.Column(db.Integer, db.ForeignKey('user.id'))