from flask_wtf import FlaskForm
from wtforms import StringField,PasswordField
from wtforms.validators import DataRequired,Email,Length,EqualTo
class LoginForm(FlaskForm):
    email=StringField('Email',[DataRequired(),Email(),Length(max=254)])
    password=PasswordField('Password',[DataRequired(),Length(max=128)])
class RegisterForm(LoginForm):
    password=PasswordField('Password',[DataRequired(),Length(min=8,max=128)])
    confirm=PasswordField('Confirm password',[DataRequired(),EqualTo('password')])
class ActionForm(FlaskForm): pass
