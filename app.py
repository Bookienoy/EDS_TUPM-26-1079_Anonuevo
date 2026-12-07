import os,secrets,json
from pathlib import Path
from flask import Flask,render_template,redirect,url_for,flash,send_from_directory,abort
from flask_login import LoginManager,login_user,logout_user,login_required,current_user
from flask_wtf.csrf import CSRFProtect
from models import db,User
from forms import LoginForm,RegisterForm,ActionForm
from analysis.pipeline import run
from werkzeug.security import generate_password_hash,check_password_hash
ROOT=Path(__file__).resolve().parent
app=Flask(__name__)
app.config.update(SECRET_KEY=os.environ.get('SECRET_KEY') or secrets.token_hex(32),SQLALCHEMY_DATABASE_URI='sqlite:///accounts.db',SQLALCHEMY_TRACK_MODIFICATIONS=False,SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Lax')
db.init_app(app); CSRFProtect(app)
login=LoginManager(app); login.login_view='signin'
@login.user_loader
def load_user(uid):
    return db.session.get(User,int(uid)) if uid.isdigit() else None
@app.context_processor
def actions(): return dict(action=ActionForm())
@app.route('/')
def home(): return render_template('home.html')
@app.route('/signup',methods=['GET','POST'])
def signup():
    form=RegisterForm()
    if form.validate_on_submit():
        email=form.email.data.strip().lower()
        if User.query.filter_by(email=email).first(): flash('Email already registered.')
        else:
            db.session.add(User(email=email,password_hash=generate_password_hash(form.password.data)))
            try: db.session.commit()
            except Exception:
                db.session.rollback(); flash('Registration could not be saved.'); return render_template('auth.html',form=form,title='Sign Up')
            flash('Account created. Please sign in.'); return redirect(url_for('signin'))
    return render_template('auth.html',form=form,title='Sign Up')
@app.route('/signin',methods=['GET','POST'])
def signin():
    form=LoginForm()
    if form.validate_on_submit():
        user=User.query.filter_by(email=form.email.data.strip().lower()).first()
        if user and check_password_hash(user.password_hash,form.password.data): login_user(user); return redirect(url_for('dashboard'))
        flash('Invalid email or password.')
    return render_template('auth.html',form=form,title='Sign In')
@app.post('/signout')
@login_required
def signout():
    logout_user(); return render_template('signedout.html')
@app.get('/dashboard')
@login_required
def dashboard():
    p=ROOT/'outputs/tables/summary.json'
    return render_template('dashboard.html',result=json.loads(p.read_text()) if p.exists() else None)
@app.post('/refresh')
@login_required
def refresh():
    try: run(); flash('Analysis regenerated successfully.')
    except (ValueError,OSError,KeyError) as e: flash('Analysis failed: '+str(e))
    return redirect(url_for('dashboard'))
@app.get('/dataset')
@login_required
def dataset():
    import pandas as pd
    p=ROOT/'outputs/tables/cleaned.csv'
    return render_template('dataset.html',preview=pd.read_csv(p).head(12).to_html(index=False,classes='data') if p.exists() else None)
@app.get('/outputs/<path:name>')
@login_required
def output(name):
    allowed={'static/histogram.png','static/boxplot.png','static/scatter.png','animations/recovery.html','animations/reduction.html','tables/statistics.csv','tables/summary.json','tables/cleaned.csv'}
    if name not in allowed: abort(404)
    return send_from_directory(ROOT/'outputs',name)
@app.get('/about')
def about(): return render_template('about.html')
@app.errorhandler(400)
def bad(e): return 'Invalid or expired form. Return to the previous page and try again.',400
with app.app_context(): db.create_all()
if __name__=='__main__': app.run()
