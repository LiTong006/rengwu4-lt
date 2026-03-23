from app import app, db
from models import User, College, Category
from werkzeug.security import generate_password_hash

with app.app_context():
    # 1. 确保表存在
    db.create_all()

    # 2. 强制创建/重置管理员
    admin = User.query.filter_by(username='admin').first()
    if admin:
        db.session.delete(admin)
        db.session.commit()
        print(">>> 已删除旧的 admin 账号")

    # 创建新管理员 (密码: 123)
    hashed_pw = generate_password_hash('123')
    new_admin = User(
        username='admin',
        password=hashed_pw,
        name='超级管理员',
        role='admin',
        college='系统管理部'
    )
    db.session.add(new_admin)
    print(">>> 管理员账号已创建：admin / 123")

    # 3. 补充默认学院 (如果为空)
    if College.query.count() == 0:
        colleges = ['计算机学院', '艺术学院', '外国语学院', '经管学院']
        for c in colleges:
            db.session.add(College(name=c))
        print(f">>> 已初始化 {len(colleges)} 个学院")

    # 4. 补充默认分类 (如果为空)
    if Category.query.count() == 0:
        cats = ['学术讲座', '文艺演出', '体育竞技', '志愿服务', '社团招新']
        for c in cats:
            db.session.add(Category(name=c))
        print(f">>> 已初始化 {len(cats)} 个分类")

    db.session.commit()
    print(">>> 修复完成！请重启 flask 程序并登录。")