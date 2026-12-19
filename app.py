import os
import secrets
import re
from datetime import date, timedelta
from pathlib import Path
from functools import wraps
from uuid import uuid4

import click
from dotenv import load_dotenv
from flask import (Flask, abort, flash, g, redirect, render_template, request,
                   send_from_directory, session, url_for)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from db import get_db, query, execute, close_db, init_sqlite
from rules import eligibility, STATUSES, BRANCHES

load_dotenv()
app = Flask(__name__, instance_relative_config=True)
app.config.update(SECRET_KEY=os.getenv('SECRET_KEY') or secrets.token_hex(32),
    DB_ENGINE=os.getenv('DB_ENGINE','sqlite'), SQLITE_PATH=str(Path(app.instance_path)/'placement.sqlite'),
    UPLOAD_FOLDER=str(Path(app.instance_path)/'resumes'), MAX_CONTENT_LENGTH=6*1024*1024,
    SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax',
    SESSION_COOKIE_SECURE=os.getenv('COOKIE_SECURE')=='1', PERMANENT_SESSION_LIFETIME=timedelta(hours=8))
Path(app.instance_path).mkdir(exist_ok=True)
Path(app.config['UPLOAD_FOLDER']).mkdir(exist_ok=True)
app.teardown_appcontext(close_db)

@app.before_request
def before():
    g.user = None
    if session.get('user_id'):
        g.user = query('SELECT id,name,email,role FROM users WHERE id=?',(session['user_id'],),one=True)
    if request.method == 'POST':
        supplied = request.form.get('csrf_token','')
        if not session.get('csrf') or not secrets.compare_digest(supplied, session['csrf']):
            abort(400, 'Invalid form token. Reload the page and try again.')

@app.context_processor
def globals_for_template():
    if 'csrf' not in session:
        session['csrf'] = secrets.token_hex(32)
    return dict(csrf_token=session['csrf'], statuses=STATUSES, branches=BRANCHES, today=date.today().isoformat())

@app.after_request
def security_headers(response):
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['X-Frame-Options']='DENY'
    response.headers['Referrer-Policy']='same-origin'
    if g.get('user'):
        response.headers['Cache-Control']='no-store'
    return response

def role_required(role=None):
    def decorator(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            if not g.user: return redirect(url_for('login'))
            if role and g.user['role'] != role: abort(403)
            return fn(*args, **kwargs)
        return wrapped
    return decorator

def commit():
    get_db().commit()

def student():
    return query('SELECT * FROM students WHERE user_id=?',(g.user['id'],),one=True)

def valid_email(email):
    return len(email)<=190 and bool(re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email))

def form_text(key, maxlen=120, required=True):
    value=request.form.get(key,'').strip()
    if (required and not value) or len(value)>maxlen:
        raise ValueError(f'Please enter a valid {key.replace("_"," ")}.')
    return value

def number(key, lower, upper, cast=int):
    try: value=cast(request.form.get(key,''))
    except (ValueError, TypeError): raise ValueError(f'Enter a valid {key.replace("_"," ")}.')
    if not lower<=value<=upper: raise ValueError(f'{key.replace("_"," ").capitalize()} must be between {lower} and {upper}.')
    return value

@app.route('/')
def index():
    if g.user: return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/register', methods=['GET','POST'])
def register():
    if g.user: return redirect(url_for('dashboard'))
    if request.method=='POST':
        try:
            name=form_text('name')
            email=form_text('email',190).lower()
            password=request.form.get('password','')
            if not valid_email(email): raise ValueError('Enter a valid email address.')
            if not 10<=len(password)<=128: raise ValueError('Use a password of 10–128 characters.')
            if query('SELECT id FROM users WHERE email=?',(email,),one=True): raise ValueError('An account with this email already exists.')
            uid=execute('INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,?)',(name,email,generate_password_hash(password),'student'))
            execute('INSERT INTO students(user_id) VALUES(?)',(uid,))
            commit()
            flash('Account created. Sign in to complete your profile.','success')
            return redirect(url_for('login'))
        except ValueError as e: flash(str(e),'danger')
    return render_template('auth.html', register=True)

@app.route('/login', methods=['GET','POST'])
def login():
    if g.user: return redirect(url_for('dashboard'))
    if request.method=='POST':
        email=request.form.get('email','').strip().lower()
        user=query('SELECT * FROM users WHERE email=?',(email,),one=True)
        password=request.form.get('password','')
        if user and len(password)<=128 and check_password_hash(user['password_hash'],password):
            session.clear()
            session['user_id']=user['id']
            session.permanent=True
            return redirect(url_for('dashboard'))
        flash('Incorrect email or password.','danger')
    return render_template('auth.html',register=False)

@app.post('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

JOB_SELECT='SELECT j.*, c.name AS company, c.industry FROM jobs j JOIN companies c ON j.company_id=c.id'
APP_SELECT='SELECT a.*, j.title, j.salary, c.name AS company, u.name AS student_name, u.email, s.roll_no, s.branch, s.cgpa, s.resume_file FROM applications a JOIN jobs j ON a.job_id=j.id JOIN companies c ON j.company_id=c.id JOIN students s ON a.student_id=s.user_id JOIN users u ON s.user_id=u.id'

@app.route('/dashboard')
@role_required()
def dashboard():
    if g.user['role']=='admin':
        counts={label:query(sql,one=True)['n'] for label,sql in {
            'Students':'SELECT COUNT(*) AS n FROM students','Companies':'SELECT COUNT(*) AS n FROM companies',
            'Applications':'SELECT COUNT(*) AS n FROM applications','Placed students':"SELECT COUNT(DISTINCT student_id) AS n FROM applications WHERE status='Selected'"}.items()}
        status_counts={r['status']:r['n'] for r in query('SELECT status, COUNT(*) AS n FROM applications GROUP BY status')}
        branch_counts=query("SELECT COALESCE(s.branch,'Unspecified') AS branch, COUNT(DISTINCT a.student_id) AS n FROM applications a JOIN students s ON a.student_id=s.user_id WHERE a.status='Selected' GROUP BY s.branch")
        return render_template('dashboard.html',admin=True,counts=counts,status_counts=[status_counts.get(s,0) for s in STATUSES],branch_counts=branch_counts,applications=query(APP_SELECT+' ORDER BY a.id DESC LIMIT 6'))
    s=student()
    jobs=query(JOB_SELECT+' WHERE j.active=1 AND j.deadline>=? ORDER BY j.deadline',(date.today().isoformat(),))
    apps=query(APP_SELECT+' WHERE a.student_id=? ORDER BY a.id DESC',(g.user['id'],))
    counts={'Open opportunities':len(jobs),'Eligible jobs':sum(not eligibility(s,j) for j in jobs),
            'My applications':len(apps),'Offers':sum(a['status']=='Selected' for a in apps)}
    return render_template('dashboard.html',admin=False,counts=counts,student=s,jobs=jobs[:3],applications=apps[:5])

@app.route('/profile',methods=['GET','POST'])
@role_required('student')
def profile():
    s=student()
    if request.method=='POST':
        try:
            roll=form_text('roll_no',40)
            branch=form_text('branch',80)
            if branch not in BRANCHES: raise ValueError('Choose a valid branch.')
            graduation=number('graduation_year',2000,2100)
            cgpa=number('cgpa',0,10,float)
            backlogs=number('backlogs',0,100)
            phone=form_text('phone',30,False)
            if query('SELECT user_id FROM students WHERE roll_no=? AND user_id<>?',(roll,g.user['id']),one=True):
                raise ValueError('This roll number is already registered.')
            execute('UPDATE students SET roll_no=?,branch=?,graduation_year=?,cgpa=?,backlogs=?,phone=? WHERE user_id=?',(roll,branch,graduation,cgpa,backlogs,phone,g.user['id']))
            commit(); flash('Profile updated.','success')
            return redirect(url_for('profile'))
        except ValueError as e: flash(str(e),'danger')
    return render_template('profile.html',student=s)

@app.post('/resume')
@role_required('student')
def upload_resume():
    file=request.files.get('resume')
    if not file or not file.filename or Path(file.filename).suffix.lower()!='.pdf':
        flash('Choose a PDF resume.','danger'); return redirect(url_for('profile'))
    data=file.stream.read(5*1024*1024+1)
    if not data.startswith(b'%PDF-') or len(data)>5*1024*1024:
        flash('Upload a valid PDF of at most 5 MB.','danger'); return redirect(url_for('profile'))
    old=student()['resume_file']
    filename=uuid4().hex+'.pdf'
    p=Path(app.config['UPLOAD_FOLDER'])/filename
    p.write_bytes(data)
    try:
        execute('UPDATE students SET resume_file=?,resume_name=? WHERE user_id=?',(filename,secure_filename(file.filename)[:255] or 'resume.pdf',g.user['id']))
        commit()
    except Exception:
        p.unlink(missing_ok=True); raise
    if old: (Path(app.config['UPLOAD_FOLDER'])/old).unlink(missing_ok=True)
    flash('Resume uploaded successfully.','success')
    return redirect(url_for('profile'))

@app.get('/resume/<int:uid>')
@role_required()
def download_resume(uid):
    if g.user['role']!='admin' and g.user['id']!=uid: abort(403)
    s=query('SELECT resume_file,resume_name FROM students WHERE user_id=?',(uid,),one=True)
    if not s or not s['resume_file']: abort(404)
    return send_from_directory(app.config['UPLOAD_FOLDER'],s['resume_file'],as_attachment=True,download_name=s['resume_name'],mimetype='application/pdf')

@app.route('/jobs')
@role_required('student')
def jobs():
    s=student()
    rows=query(JOB_SELECT+' WHERE j.active=1 AND j.deadline>=? ORDER BY j.deadline',(date.today().isoformat(),))
    applied={r['job_id'] for r in query('SELECT job_id FROM applications WHERE student_id=?',(g.user['id'],))}
    return render_template('jobs.html',jobs=rows,reasons={j['id']:eligibility(s,j) for j in rows},applied=applied)

@app.post('/jobs/<int:jid>/apply')
@role_required('student')
def apply(jid):
    job=query('SELECT * FROM jobs WHERE id=?',(jid,),one=True)
    if not job: abort(404)
    if query('SELECT id FROM applications WHERE job_id=? AND student_id=?',(jid,g.user['id']),one=True):
        flash('You have already applied.','warning')
    else:
        reasons=eligibility(student(),job)
        if reasons: flash(' '.join(reasons),'danger')
        else:
            try:
                execute('INSERT INTO applications(student_id,job_id) VALUES(?,?)',(g.user['id'],jid)); commit()
                flash('Application submitted!','success')
            except Exception as exc:
                get_db().rollback()
                if not isinstance(exc, __import__('sqlite3').IntegrityError) and exc.__class__.__name__!='IntegrityError': raise
                flash('Application already exists or could not be submitted.','warning')
    return redirect(url_for('jobs'))

@app.route('/applications')
@role_required()
def applications():
    admin=g.user['role']=='admin'
    rows=query(APP_SELECT+' ORDER BY a.id DESC') if admin else query(APP_SELECT+' WHERE a.student_id=? ORDER BY a.id DESC',(g.user['id'],))
    return render_template('applications.html',rows=rows,admin=admin)

@app.post('/admin/applications/<int:aid>')
@role_required('admin')
def update_status(aid):
    status=request.form.get('status')
    if status not in STATUSES: abort(400)
    if not query('SELECT id FROM applications WHERE id=?',(aid,),one=True): abort(404)
    execute('UPDATE applications SET status=?,updated_at=CURRENT_TIMESTAMP WHERE id=?',(status,aid))
    commit(); flash('Application status updated.','success')
    return redirect(url_for('applications'))

@app.route('/admin/students')
@role_required('admin')
def manage_students():
    rows=query('SELECT s.*,u.name,u.email FROM students s JOIN users u ON s.user_id=u.id ORDER BY u.name')
    return render_template('students.html',rows=rows)

@app.route('/admin/students/<int:uid>',methods=['GET','POST'])
@role_required('admin')
def edit_student(uid):
    row=query('SELECT s.*,u.name,u.email FROM students s JOIN users u ON s.user_id=u.id WHERE user_id=?',(uid,),one=True)
    if not row: abort(404)
    if request.method=='POST':
        try:
            name=form_text('name'); roll=form_text('roll_no',40); branch=form_text('branch',80)
            if branch not in BRANCHES: raise ValueError('Invalid branch.')
            cgpa=number('cgpa',0,10,float); backlogs=number('backlogs',0,100); year=number('graduation_year',2000,2100)
            if query('SELECT user_id FROM students WHERE roll_no=? AND user_id<>?',(roll,uid),one=True): raise ValueError('Roll number already used.')
            execute('UPDATE users SET name=? WHERE id=?',(name,uid))
            execute('UPDATE students SET roll_no=?,branch=?,cgpa=?,backlogs=?,graduation_year=? WHERE user_id=?',(roll,branch,cgpa,backlogs,year,uid))
            commit(); flash('Student updated.','success'); return redirect(url_for('manage_students'))
        except ValueError as e: flash(str(e),'danger')
    return render_template('student_edit.html',student=row)

@app.route('/admin/companies',methods=['GET','POST'])
@app.route('/admin/companies/<int:cid>',methods=['GET','POST'])
@role_required('admin')
def manage_companies(cid=None):
    company=query('SELECT * FROM companies WHERE id=?',(cid,),one=True) if cid else None
    if cid and not company: abort(404)
    if request.method=='POST':
        try:
            name=form_text('name'); industry=form_text('industry',100); website=form_text('website',255,False); desc=form_text('description',5000)
            if website and not re.match(r'^https?://[^\s]+$',website): raise ValueError('Website must start with https:// or http://.')
            if query('SELECT id FROM companies WHERE name=? AND id<>?',(name,cid or 0),one=True): raise ValueError('Company name already exists.')
            if cid: execute('UPDATE companies SET name=?,industry=?,website=?,description=? WHERE id=?',(name,industry,website,desc,cid))
            else: execute('INSERT INTO companies(name,industry,website,description) VALUES(?,?,?,?)',(name,industry,website,desc))
            commit(); flash('Company saved.','success'); return redirect(url_for('manage_companies'))
        except ValueError as e: flash(str(e),'danger')
    return render_template('companies.html',rows=query('SELECT * FROM companies ORDER BY name'),company=company)

@app.post('/admin/companies/<int:cid>/delete')
@role_required('admin')
def delete_company(cid):
    if query('SELECT id FROM jobs WHERE company_id=?',(cid,),one=True): flash('Company has job listings and cannot be deleted.','warning')
    else: execute('DELETE FROM companies WHERE id=?',(cid,)); commit(); flash('Company removed.','success')
    return redirect(url_for('manage_companies'))

@app.route('/admin/jobs',methods=['GET','POST'])
@app.route('/admin/jobs/<int:jid>',methods=['GET','POST'])
@role_required('admin')
def manage_jobs(jid=None):
    job=query('SELECT * FROM jobs WHERE id=?',(jid,),one=True) if jid else None
    if jid and not job: abort(404)
    companies=query('SELECT * FROM companies ORDER BY name')
    if request.method=='POST':
        try:
            company=number('company_id',1,2147483647)
            if not any(c['id']==company for c in companies): raise ValueError('Select a company.')
            selected=request.form.getlist('branches')
            if not selected or any(b not in (*BRANCHES,'All') for b in selected): raise ValueError('Choose eligible branches.')
            deadline=date.fromisoformat(request.form.get('deadline','')).isoformat()
            fields=(company,form_text('title'),form_text('location'),form_text('job_type',40),form_text('salary',80),form_text('description',5000),
                number('min_cgpa',0,10,float),number('max_backlogs',0,100),','.join(selected),number('graduation_year',2000,2100),deadline,int('active' in request.form))
            if jid: execute('UPDATE jobs SET company_id=?,title=?,location=?,job_type=?,salary=?,description=?,min_cgpa=?,max_backlogs=?,branches=?,graduation_year=?,deadline=?,active=? WHERE id=?',fields+(jid,))
            else: execute('INSERT INTO jobs(company_id,title,location,job_type,salary,description,min_cgpa,max_backlogs,branches,graduation_year,deadline,active) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',fields)
            commit(); flash('Job saved.','success'); return redirect(url_for('manage_jobs'))
        except ValueError as e: flash(str(e),'danger')
    return render_template('manage_jobs.html',rows=query(JOB_SELECT+' ORDER BY j.id DESC'),job=job,companies=companies)

@app.post('/admin/jobs/<int:jid>/toggle')
@role_required('admin')
def toggle_job(jid):
    execute('UPDATE jobs SET active=1-active WHERE id=?',(jid,)); commit()
    flash('Job visibility updated.','success'); return redirect(url_for('manage_jobs'))

@app.get('/admin/placements')
@role_required('admin')
def placements():
    rows=query(APP_SELECT+" WHERE a.status='Selected' ORDER BY a.updated_at DESC")
    return render_template('placements.html',rows=rows)

@app.errorhandler(413)
def too_large(e):
    return render_template('error.html',code=413,message='File too large. PDF resumes must be at most 5 MB.'),413

@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
def error(e):
    return render_template('error.html',code=e.code,message=e.description),e.code

@app.cli.command('init-db')
def init_db_command():
    if app.config['DB_ENGINE']!='sqlite':
        click.echo('For MySQL, run database.sql using MySQL Workbench first.'); return
    init_sqlite(); click.echo('SQLite database initialized.')

@app.cli.command('create-admin')
@click.option('--email',prompt=True)
@click.option('--name',prompt=True)
@click.password_option()
def create_admin(email,name,password):
    email=email.strip().lower()
    if not valid_email(email) or not name.strip() or len(name)>120 or not 10<=len(password)<=128: raise click.ClickException('Valid email, name, and 10–128 character password required.')
    if query('SELECT id FROM users WHERE email=?',(email,),one=True): raise click.ClickException('Email already exists.')
    execute('INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,?)',(name.strip(),email,generate_password_hash(password),'admin'))
    commit(); click.echo('Admin created.')

@app.cli.command('seed-demo')
def seed_demo():
    year=date.today().year+1
    for name,industry,title,loc,salary,cgpa in [
        ('Nimbus Labs','Software','Graduate Software Engineer','Bengaluru','₹6–9 LPA',7.0),
        ('BluePeak Analytics','Data & AI','Junior Data Analyst','Hyderabad','₹5–7 LPA',6.5),
        ('Orbit Systems','Technology','Associate QA Engineer','Pune','₹4–6 LPA',6.0)]:
        c=query('SELECT id FROM companies WHERE name=?',(name,),one=True)
        cid=c['id'] if c else execute('INSERT INTO companies(name,industry,website,description) VALUES(?,?,?,?)',(name,industry,'','Fictional company for project demonstration.'))
        if not query('SELECT id FROM jobs WHERE company_id=? AND title=?',(cid,title),one=True):
            execute('INSERT INTO jobs(company_id,title,location,job_type,salary,description,min_cgpa,max_backlogs,branches,graduation_year,deadline,active) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
                (cid,title,loc,'Full-time',salary,'Join our graduate hiring program and work with a supportive team. Demonstration listing, not a real vacancy.',cgpa,0,'All',year,(date.today()+timedelta(days=60)).isoformat(),1))
    commit(); click.echo(f'Demo jobs added for graduation year {year}.')

if __name__=='__main__':
    app.run()
