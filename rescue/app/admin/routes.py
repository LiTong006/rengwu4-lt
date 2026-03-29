import os
from functools import wraps
from flask import render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from app.extensions import db
from app.admin import bp
# 确保引入了所有需要的模型
from app.models import Animal, Adoption, User, Donation, Post


# --- 权限控制装饰器 ---
def admin_required(f):
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        # 只有 admin (管理员) 和 staff (工作人员) 可以访问
        if current_user.role not in ['admin', 'staff']:
            flash('您没有权限访问后台管理系统', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)

    return decorated_function


# --- 1. 仪表盘首页 ---
@bp.route('/dashboard')
@admin_required
def dashboard():
    # 统计数据
    stats = {
        'animal_count': Animal.query.count(),
        'adoptable_count': Animal.query.filter_by(status='adoptable').count(),
        'pending_apps': Adoption.query.filter_by(status='submitted').count(),
        'user_count': User.query.count(),
        # 计算捐赠总额 (处理可能为 None 的情况)
        'total_donation': db.session.query(db.func.sum(Donation.amount)).scalar() or 0,
        'post_count': Post.query.count()
    }
    # 获取最新的 5 条待办申请
    recent_apps = Adoption.query.filter_by(status='submitted').order_by(Adoption.apply_time.desc()).limit(5).all()
    return render_template('admin/dashboard.html', stats=stats, recent_apps=recent_apps)


# --- 2. 动物管理 (增删改查) ---
@bp.route('/animals')
@admin_required
def manage_animals():
    animals = Animal.query.order_by(Animal.created_at.desc()).all()
    return render_template('admin/manage_animals.html', animals=animals)


@bp.route('/animals/add', methods=['GET', 'POST'])
@admin_required
def add_animal():
    if request.method == 'POST':
        name = request.form.get('name')
        species = request.form.get('species')
        status = request.form.get('status')
        gender = request.form.get('gender')
        age = request.form.get('age')
        health = request.form.get('health_status')
        desc = request.form.get('description')

        # 图片上传处理
        file = request.files.get('image')
        filename = None
        if file and file.filename != '':
            filename = secure_filename(file.filename)
            save_path = os.path.join(current_app.config['UPLOAD_FOLDER'])
            if not os.path.exists(save_path):
                os.makedirs(save_path)
            file.save(os.path.join(save_path, filename))

        animal = Animal(
            name=name, species=species, status=status,
            gender=gender, age=age, health_status=health,
            description=desc, image_file=filename
        )
        db.session.add(animal)
        db.session.commit()
        flash(f'动物 {name} 发布成功！', 'success')
        return redirect(url_for('admin.manage_animals'))

    return render_template('admin/edit_animal.html', animal=None, title="发布新动物")


@bp.route('/animals/edit/<int:id>', methods=['GET', 'POST'])
@admin_required
def edit_animal(id):
    animal = Animal.query.get_or_404(id)
    if request.method == 'POST':
        animal.name = request.form.get('name')
        animal.species = request.form.get('species')
        animal.status = request.form.get('status')
        animal.gender = request.form.get('gender')
        animal.age = request.form.get('age')
        animal.health_status = request.form.get('health_status')
        animal.description = request.form.get('description')

        file = request.files.get('image')
        if file and file.filename != '':
            filename = secure_filename(file.filename)
            save_path = os.path.join(current_app.config['UPLOAD_FOLDER'])
            file.save(os.path.join(save_path, filename))
            animal.image_file = filename

        db.session.commit()
        flash('动物信息更新成功', 'success')
        return redirect(url_for('admin.manage_animals'))

    return render_template('admin/edit_animal.html', animal=animal, title="编辑动物档案")


@bp.route('/animals/delete/<int:id>')
@admin_required
def delete_animal(id):
    animal = Animal.query.get_or_404(id)
    db.session.delete(animal)
    db.session.commit()
    flash('已删除该动物档案', 'warning')
    return redirect(url_for('admin.manage_animals'))


# --- 3. 领养申请审核 ---
@bp.route('/applications')
@admin_required
def applications():
    # 按时间倒序显示所有申请
    apps = Adoption.query.order_by(Adoption.apply_time.desc()).all()
    return render_template('admin/applications.html', apps=apps)


@bp.route('/application/<int:id>/<action>')
@admin_required
def process_application(id, action):
    app = Adoption.query.get_or_404(id)
    if action == 'approve':
        app.status = 'approved'
        app.animal.status = 'adopted'  # 联动：动物状态变为已领养
        flash('申请已通过', 'success')
    elif action == 'reject':
        app.status = 'rejected'
        app.animal.status = 'adoptable'  # 联动：动物恢复为待领养
        flash('申请已驳回', 'info')

    db.session.commit()
    return redirect(url_for('admin.applications'))


# --- 4. 用户管理 ---
@bp.route('/users')
@admin_required
def users():
    users_list = User.query.order_by(User.id.desc()).all()
    return render_template('admin/users.html', users=users_list)


# --- 5. 资讯/文章管理 ---
@bp.route('/posts')
@admin_required
def manage_posts():
    posts = Post.query.order_by(Post.created_at.desc()).all()
    return render_template('admin/manage_posts.html', posts=posts)


@bp.route('/posts/add', methods=['GET', 'POST'])
@admin_required
def add_post():
    if request.method == 'POST':
        title = request.form.get('title')
        category = request.form.get('category')
        content = request.form.get('content')

        post = Post(title=title, category=category, content=content, author_id=current_user.id)
        db.session.add(post)
        db.session.commit()
        flash('文章发布成功', 'success')
        return redirect(url_for('admin.manage_posts'))
    return render_template('admin/edit_post.html', post=None)


@bp.route('/posts/delete/<int:id>')
@admin_required
def delete_post(id):
    post = Post.query.get_or_404(id)
    db.session.delete(post)
    db.session.commit()
    flash('文章已删除', 'info')
    return redirect(url_for('admin.manage_posts'))