# -*- coding: utf-8 -*-
import random
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash
from app import app
from extensions import db
# 确保引入了 ClassInfo 用于填充班级设置
from models import College, Category, User, Activity, Registration, ClassInfo, Comment


def seed_all():
    with app.app_context():
        print("🚀 正在清理旧数据 (可选)...")
        # db.drop_all() # 如果想彻底重置，取消注释这两行
        # db.create_all()

        print("🚀 开始生成测试数据...")

        # ==========================================
        # 1. 基础设置：学院 & 班级 & 分类
        # ==========================================
        colleges_data = ["计算机学院", "艺术学院", "外国语学院", "经管学院"]
        categories_data = ["学术讲座", "体育竞技", "志愿服务", "社团招新", "文艺演出"]

        # 存储对象以便后续使用
        db_colleges = []

        for c_name in colleges_data:
            col = College.query.filter_by(name=c_name).first()
            if not col:
                col = College(name=c_name)
                db.session.add(col)
                db.session.commit()  # 提交以获取 ID
            db_colleges.append(col)

            # 为每个学院生成 3 个班级 (填充 ClassInfo 表)
            for i in range(1, 4):
                class_name = f"{c_name}{2022 + i}级{i}班"
                if not ClassInfo.query.filter_by(name=class_name, college_id=col.id).first():
                    db.session.add(ClassInfo(name=class_name, college_id=col.id))

        db.session.commit()

        for c_name in categories_data:
            if not Category.query.filter_by(name=c_name).first():
                db.session.add(Category(name=c_name))
        db.session.commit()

        # ==========================================
        # 2. 用户生成 (管理员/发起人/学生)
        # ==========================================
        default_pw = generate_password_hash("123")  # 统一密码 123
        users_list = []
        organizers_list = []

        # 2.1 创建特定管理员 (方便测试)
        if not User.query.filter_by(username='admin').first():
            db.session.add(User(username='admin', password=default_pw, name='超级管理员', role='super_admin',
                                college='系统管理部'))

        if not User.query.filter_by(username='school_admin').first():
            db.session.add(User(username='school_admin', password=default_pw, name='校团委老师', role='school_admin',
                                college='校团委'))

        # 为每个学院创建一个管理员
        for col in db_colleges:
            u_name = f"admin_{col.id}"
            if not User.query.filter_by(username=u_name).first():
                db.session.add(User(
                    username=u_name, password=default_pw,
                    name=f"{col.name}管理员", role='college_admin', college=col.name
                ))

        # 2.2 创建发起人 (Organizers)
        for i in range(10):
            col = random.choice(db_colleges)
            # 从该学院下随机选一个班级名称
            cls_obj = ClassInfo.query.filter_by(college_id=col.id).first()
            cls_name = cls_obj.name if cls_obj else "默认班级"

            u = User(
                username=f"org{i}", password=default_pw, name=f"发起人{i}",
                college=col.name, class_name=cls_name,
                student_id=f"ORG{202300 + i}", role="organizer"
            )
            db.session.add(u)
            organizers_list.append(u)

        db.session.commit()  # 提交发起人以获取 ID

        # 2.3 创建学生 (Students)
        for i in range(30):
            col = random.choice(db_colleges)
            cls_objs = ClassInfo.query.filter_by(college_id=col.id).all()
            cls_name = random.choice(cls_objs).name if cls_objs else "默认班级"

            u = User(
                username=f"stu{i}", password=default_pw, name=f"学生{i}",
                college=col.name, class_name=cls_name,
                student_id=f"2023{1000 + i}", role="student"
            )
            db.session.add(u)
            users_list.append(u)

        db.session.commit()

        # 重新查询一遍，确保 ID 存在
        all_organizers = User.query.filter_by(role='organizer').all()
        all_students = User.query.filter_by(role='student').all()

        # ==========================================
        # 3. 活动生成 (已发布 & 待审核)
        # ==========================================

        # 3.1 生成【已发布】活动 (Status = 1)
        for i in range(15):
            org = random.choice(all_organizers)
            start_time = datetime.now() + timedelta(days=random.randint(-5, 10))  # 有过去的也有未来的

            act = Activity(
                title=f"已发布活动-{i}",
                category=random.choice(categories_data),
                time=start_time.strftime("%Y-%m-%d %H:%M"),
                end_time=(start_time + timedelta(hours=2)).strftime("%Y-%m-%d %H:%M"),
                location=f"教学楼 {random.randint(100, 500)}",
                description="这是一个已经通过审核并发布的活动，学生可以报名。",
                organizer_id=org.id,
                max_people=random.randint(10, 100),
                status=1,  # ✅ 已发布
                level='college' if random.random() > 0.2 else 'school',  # 20%概率是校级
                apply_type=random.choice(['instant', 'approval'])
            )
            db.session.add(act)

        # 3.2 生成【待审核】活动 (Status = 0) -> 重点需求
        for i in range(8):
            org = random.choice(all_organizers)
            start_time = datetime.now() + timedelta(days=random.randint(5, 20))

            act = Activity(
                title=f"待审核活动-{i}",
                category=random.choice(categories_data),
                time=start_time.strftime("%Y-%m-%d %H:%M"),
                end_time=(start_time + timedelta(hours=3)).strftime("%Y-%m-%d %H:%M"),
                location=f"操场区域 {i}",
                description="⚠️ 这个活动正在等待管理员审核，目前在前台应该不可见，但在后台可见。",
                organizer_id=org.id,
                max_people=50,
                status=0,  # ✅ 待审核
                level='college'
            )
            db.session.add(act)

        # 3.3 生成【已驳回】活动 (Status = 2)
        for i in range(3):
            org = random.choice(all_organizers)
            act = Activity(
                title=f"被驳回的活动-{i}",
                category="其他",
                time=datetime.now().strftime("%Y-%m-%d %H:%M"),
                location="未知",
                description="内容不合规，已被驳回。",
                organizer_id=org.id,
                status=2  # ✅ 已驳回
            )
            db.session.add(act)

        db.session.commit()

        # ==========================================
        # 4. 报名记录 & 评论生成
        # ==========================================
        published_acts = Activity.query.filter_by(status=1).all()

        if published_acts and all_students:
            for _ in range(60):
                stu = random.choice(all_students)
                act = random.choice(published_acts)

                # 避免重复报名
                if not Registration.query.filter_by(user_id=stu.id, activity_id=act.id).first():
                    reg_status = 'approved' if act.apply_type == 'instant' else 'pending'
                    reg = Registration(
                        user_id=stu.id,
                        activity_id=act.id,
                        status=reg_status,
                        has_checked_in=random.choice([True, False]) if reg_status == 'approved' else False
                    )
                    db.session.add(reg)

                    # 如果已签到，随机加个评论
                    if reg.has_checked_in and random.random() > 0.7:
                        comment = Comment(
                            user_id=stu.id,
                            activity_id=act.id,
                            content=random.choice(["活动很有趣！", "组织得不错", "希望下次还有", "讲师水平很高"]),
                            rating=random.randint(3, 5)
                        )
                        db.session.add(comment)

        db.session.commit()
        print("✅ 测试数据生成完成！")
        print(f"👉 生成了 {len(db_colleges)} 个学院，每个学院 3 个班级")
        print(f"👉 生成了 1 个超级管理员 (admin/123)")
        print(f"👉 生成了 {len(db_colleges)} 个院级管理员 (admin_1, admin_2... / 123)")
        print(f"👉 生成了 待审核活动 (status=0) 以供测试")


if __name__ == "__main__":
    seed_all()