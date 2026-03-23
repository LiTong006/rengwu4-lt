from extensions import db
from datetime import datetime

class College(db.Model):
    __tablename__ = 'college'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)

    # 反向关系：一个学院有多个班级
    classes = db.relationship('ClassInfo', backref='college', lazy=True, cascade='all, delete-orphan')

class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)

class ClassInfo(db.Model):
    __tablename__ = 'class_info'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)

    # 关键：归属学院
    college_id = db.Column(db.Integer, db.ForeignKey('college.id'), nullable=False)

    # 同一个学院下班级名不重复
    __table_args__ = (
        db.UniqueConstraint('college_id', 'name', name='uq_class_college_name'),
    )

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    name = db.Column(db.String(50), nullable=False)
    college = db.Column(db.String(50))
    # 角色定义：
    # 'student': 学生
    # 'organizer': 发起人 (社团/班委)
    # 'college_admin': 学院审核员
    # 'school_admin': 校级管理员
    # 'super_admin': 超级管理员
    class_name = db.Column(db.String(50), nullable=True)
    student_id = db.Column(db.String(20), nullable=True)
    role = db.Column(db.String(20), default='student')

    def to_dict(self):
        return {
                "id": self.id,
                "username": self.username,
                "name": self.name,
                "role": self.role,
                "college": self.college,
                "class_name": self.class_name,  # 返回班级字段
                "student_id": self.student_id,  # 返回学号字段

                }


class Activity(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50))
    time = db.Column(db.String(50))
    end_time = db.Column(db.String(50))
    location = db.Column(db.String(100))
    description = db.Column(db.Text)
    max_people = db.Column(db.Integer)
    poster_url = db.Column(db.String(200))
    organizer_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    checkin_token = db.Column(db.String(64))
    checkin_expire = db.Column(db.DateTime)
    # A. 活动级别
    # 'college': 学院级 (默认), 'school': 校级
    level = db.Column(db.String(20), default='college')

    # B. 报名方式
    # 'instant': 直接报名, 'approval': 等待录取, 'file': 文件报名
    apply_type = db.Column(db.String(20), default='instant')

    allow_cancel = db.Column(db.Boolean, default=True)
    # status: 0=待审核, 1=已发布, 2=驳回
    status = db.Column(db.Integer, default=0)

    created_at = db.Column(db.DateTime, default=datetime.now)
    organizer = db.relationship('User', backref='organized_activities')

    def to_dict(self):
        return {
            "id": self.id, "title": self.title, "category": self.category,
            "time": self.time, "end_time": self.end_time, "location": self.location,
            "organizer": self.organizer.name, "organizer_college": self.organizer.college,
            "description": self.description, "poster": self.poster_url,
            "max_people": self.max_people, "status": self.status,
            "level": self.level,  # 返回级别
            "apply_type": self.apply_type,  # 返回报名方式
            "allow_cancel": self.allow_cancel,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M")
        }


class Registration(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    activity_id = db.Column(db.Integer, db.ForeignKey('activity.id'))

    # status: 'pending' (待录取), 'approved' (成功), 'rejected' (拒绝)
    status = db.Column(db.String(20), default='approved')
    file_url = db.Column(db.String(200))  # 仅 file 模式有值

    has_checked_in = db.Column(db.Boolean, default=False)
    check_in_time = db.Column(db.DateTime, nullable=True)
    create_time = db.Column(db.DateTime, default=datetime.now)

    user = db.relationship('User')
    activity = db.relationship('Activity')

    def to_dict(self):
        return {
            "id": self.id, "user_name": self.user.name, "user_id": self.user.id,
            "college": self.user.college, "status": self.status,
            "file_url": self.file_url, "has_checked_in": self.has_checked_in,
            "create_time": self.create_time.strftime("%Y-%m-%d %H:%M")
        }

class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    activity_id = db.Column(db.Integer, db.ForeignKey('activity.id'))
    content = db.Column(db.String(200))
    rating = db.Column(db.Integer)
    create_time = db.Column(db.DateTime, default=datetime.now)
    user = db.relationship('User')

class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    content = db.Column(db.String(255), nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    create_time = db.Column(db.DateTime, default=datetime.now)

    def to_dict(self):
        return {
            "id": self.id,
            "content": self.content,
            "is_read": self.is_read,
            "create_time": self.create_time.strftime("%Y-%m-%d %H:%M") if self.create_time else None
        }
