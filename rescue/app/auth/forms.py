from flask_login import current_user
from flask_wtf import FlaskForm
from sqlalchemy.testing.pickleable import User
from wtforms import StringField, PasswordField, SubmitField, SelectField
from wtforms.validators import DataRequired, Email, EqualTo, ValidationError


class LoginForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired()])
    password = PasswordField('密码', validators=[DataRequired()])
    submit = SubmitField('登录')

class RegisterForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired()])
    email = StringField('邮箱', validators=[DataRequired(), Email()])
    password = PasswordField('密码', validators=[DataRequired()])
    confirm_password = PasswordField('确认密码', validators=[DataRequired(), EqualTo('password')])
    # 简单起见，注册时可选角色，实际项目中应关闭管理员注册
    role = SelectField('角色', choices=[('user', '普通领养人'), ('staff', '工作人员')])
    submit = SubmitField('注册')


    class UpdateProfileForm(FlaskForm):
        username = StringField('用户名', validators=[DataRequired()])
        email = StringField('邮箱', validators=[DataRequired(), Email()])
        phone = StringField('手机号')
        housing_condition = StringField('住房情况', description='例如：自有住房/租房，有无封窗等')
        submit = SubmitField('更新资料')

        # 验证用户名/邮箱是否被其他人占用 (除了自己)
        def validate_username(self, username):
            if username.data != current_user.username:
                user = User.query.filter_by(username=username.data).first()
                if user:
                    raise ValidationError('该用户名已被使用。')

        def validate_email(self, email):
            if email.data != current_user.email:
                user = User.query.filter_by(email=email.data).first()
                if user:
                    raise ValidationError('该邮箱已被注册。')

    class ChangePasswordForm(FlaskForm):
        old_password = PasswordField('当前密码', validators=[DataRequired()])
        new_password = PasswordField('新密码', validators=[DataRequired()])
        confirm_password = PasswordField('确认新密码',
                                         validators=[DataRequired(), EqualTo('new_password', message='两次密码不一致')])
        submit = SubmitField('修改密码')