from flask import render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, current_user, login_required
from app.auth import bp
from app.auth.forms import LoginForm, RegisterForm
from app.models import User, Adoption, Donation
from app.extensions import db

@bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user is None or not user.check_password(form.password.data):
            flash('用户名或密码错误', 'danger')
            return redirect(url_for('auth.login'))
        login_user(user)
        next_page = request.args.get('next')
        return redirect(next_page) if next_page else redirect(url_for('main.index'))
    return render_template('auth/login.html', form=form)

@bp.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        user = User(username=form.username.data, email=form.email.data, role=form.role.data)
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash('注册成功，请登录', 'success')
        return redirect(url_for('auth.login'))
    return render_template('auth/register.html', form=form)

@bp.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('main.index'))


@bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    form = UpdateProfileForm()
    if form.validate_on_submit():
        current_user.username = form.username.data
        current_user.email = form.email.data
        current_user.phone = form.phone.data
        current_user.housing_condition = form.housing_condition.data
        db.session.commit()
        flash('个人资料已更新！', 'success')
        return redirect(url_for('auth.profile'))

    # GET请求时，预填充表单
    elif request.method == 'GET':
        form.username.data = current_user.username
        form.email.data = current_user.email
        form.phone.data = current_user.phone
        form.housing_condition.data = current_user.housing_condition

    return render_template('auth/profile.html', title='个人中心', form=form)


# --- 2. 修改密码 ---
@bp.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.old_password.data):
            flash('当前密码输入错误', 'danger')
        else:
            current_user.set_password(form.new_password.data)
            db.session.commit()
            flash('密码修改成功，请重新登录', 'success')
            return redirect(url_for('auth.logout'))
    return render_template('auth/change_password.html', title='修改密码', form=form)


# --- 3. 我的申请记录 ---
@bp.route('/my-applications')
@login_required
def my_applications():
    # 获取当前用户的所有申请
    apps = Adoption.query.filter_by(user_id=current_user.id).order_by(Adoption.apply_time.desc()).all()
    return render_template('auth/my_applications.html', apps=apps)


# --- 4. 我的捐赠记录 ---
@bp.route('/my-donations')
@login_required
def my_donations():
    donations = Donation.query.filter_by(user_id=current_user.id).order_by(Donation.created_at.desc()).all()
    return render_template('auth/my_donations.html', donations=donations)

# 在文件的最底部添加：
UpdateProfileForm = RegisterForm.UpdateProfileForm
ChangePasswordForm = RegisterForm.ChangePasswordForm
