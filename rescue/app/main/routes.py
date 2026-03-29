from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.main import bp
from app.models import Animal, Adoption, Donation, User
from app.extensions import db


@bp.route('/')
def index():
    # 1. 获取最新的 6 只待领养动物 (数量可以自己改)
    animals = Animal.query.filter_by(status='adoptable').order_by(Animal.created_at.desc()).limit(6).all()

    # 2. 获取一些统计数据，让首页看起来不那么空
    stats = {
        'saved': Animal.query.count(),  # 总救助数
        'adopted': Animal.query.filter_by(status='adopted').count()  # 已领养数
    }

    return render_template('main/index.html', animals=animals, stats=stats)


@bp.route('/animals')
def animal_list():
    # 筛选逻辑
    species = request.args.get('species')
    query = Animal.query.filter(Animal.status != 'dead')  # 不显示离世的

    if species:
        query = query.filter_by(species=species)

    animals = query.order_by(Animal.created_at.desc()).all()
    return render_template('main/animal_list.html', animals=animals)


@bp.route('/animal/<int:id>')
def animal_detail(id):
    animal = Animal.query.get_or_404(id)
    return render_template('main/animal_detail.html', animal=animal)


@bp.route('/apply/<int:animal_id>', methods=['POST'])
@login_required
def apply_adoption(animal_id):
    animal = Animal.query.get_or_404(animal_id)
    if animal.status != 'adoptable':
        flash('哎呀，手慢了，它暂时不可领养状态。', 'warning')
        return redirect(url_for('main.animal_list'))

    reason = request.form.get('reason')
    # 防止重复申请
    existing = Adoption.query.filter_by(user_id=current_user.id, animal_id=animal.id, status='submitted').first()
    if existing:
        flash('您已经提交过申请了，请耐心等待审核哦。', 'info')
        return redirect(url_for('main.animal_detail', id=animal_id))

    application = Adoption(user_id=current_user.id, animal_id=animal.id, reason=reason)
    db.session.add(application)
    db.session.commit()
    flash('申请已提交！工作人员会尽快审核。', 'success')
    return redirect(url_for('main.animal_detail', id=animal_id))


@bp.route('/donate', methods=['GET', 'POST'])
def donate():
    if request.method == 'POST':
        amount = request.form.get('amount')
        msg = request.form.get('message')
        uid = current_user.id if current_user.is_authenticated else None

        # 简单的校验
        if not amount or float(amount) <= 0:
            flash('请输入正确的金额', 'danger')
            return redirect(url_for('main.donate'))

        donation = Donation(user_id=uid, amount=float(amount), type='money', message=msg)
        db.session.add(donation)
        db.session.commit()
        flash('感谢您的爱心！好人一生平安。', 'success')
        return redirect(url_for('main.donate'))

    # 显示最新的 10 条捐赠
    donations = Donation.query.order_by(Donation.created_at.desc()).limit(10).all()
    return render_template('main/donate.html', donations=donations)