import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from flask_login import LoginManager, login_user, login_required, logout_user, current_user, UserMixin
from dotenv import load_dotenv

# Load environment vars
load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'devkey')
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///jobportal.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = os.getenv('UPLOAD_FOLDER', 'uploads')
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# ---------- Models ----------
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150))
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), default='candidate')  # 'candidate' or 'employer'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, pw):
        self.password_hash = generate_password_hash(pw)

    def check_password(self, pw):
        return check_password_hash(self.password_hash, pw)

class Job(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    location = db.Column(db.String(120))
    job_type = db.Column(db.String(50))  # e.g., Full-time, Part-time
    employer_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    posted_at = db.Column(db.DateTime, default=datetime.utcnow)

    employer = db.relationship('User', backref='jobs')

class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    job_id = db.Column(db.Integer, db.ForeignKey('job.id'))
    candidate_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    resume_filename = db.Column(db.String(300))
    cover_letter = db.Column(db.Text)
    applied_at = db.Column(db.DateTime, default=datetime.utcnow)

    job = db.relationship('Job', backref='applications')
    candidate = db.relationship('User')

# ---------- Login user loader ----------
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ---------- Routes ----------
@app.route('/')
def index():
    latest_jobs = Job.query.order_by(Job.posted_at.desc()).limit(6).all()
    return render_template('index.html', jobs=latest_jobs)

# Register
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name'].strip()
        email = request.form['email'].strip().lower()
        password = request.form['password']
        role = request.form['role'] if request.form.get('role') in ['candidate', 'employer'] else 'candidate'
        if User.query.filter_by(email=email).first():
            flash('Email already exists', 'warning')
            return redirect(url_for('register'))
        user = User(name=name, email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash('Account created. Please log in.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

# Login
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        password = request.form['password']
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user)
            flash('Logged in successfully', 'success')
            next_page = request.args.get('next') or url_for('index')
            return redirect(next_page)
        flash('Invalid credentials', 'danger')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out', 'info')
    return redirect(url_for('index'))

# Create job (employer only)
@app.route('/jobs/create', methods=['GET', 'POST'])
@login_required
def create_job():
    if current_user.role != 'employer':
        flash('Only employers can post jobs', 'warning')
        return redirect(url_for('index'))
    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        location = request.form['location']
        job_type = request.form.get('job_type', 'Full-time')
        job = Job(title=title, description=description, location=location, job_type=job_type, employer_id=current_user.id)
        db.session.add(job)
        db.session.commit()
        flash('Job posted successfully', 'success')
        return redirect(url_for('job_detail', job_id=job.id))
    return render_template('create_job.html')

# List jobs & search
@app.route('/jobs')
def jobs():
    q = request.args.get('q', '').strip()
    location = request.args.get('location', '').strip()
    query = Job.query
    if q:
        query = query.filter(Job.title.ilike(f'%{q}%') | Job.description.ilike(f'%{q}%'))
    if location:
        query = query.filter(Job.location.ilike(f'%{location}%'))
    jobs = query.order_by(Job.posted_at.desc()).all()
    return render_template('jobs.html', jobs=jobs, q=q, location=location)

# Job detail + apply
@app.route('/jobs/<int:job_id>', methods=['GET', 'POST'])
def job_detail(job_id):
    job = Job.query.get_or_404(job_id)
    if request.method == 'POST':
        if not current_user.is_authenticated or current_user.role != 'candidate':
            flash('Only logged-in candidates can apply', 'warning')
            return redirect(url_for('login'))
        # handle resume upload
        if 'resume' not in request.files:
            flash('No resume uploaded', 'warning')
            return redirect(url_for('job_detail', job_id=job_id))
        resume = request.files['resume']
        if resume.filename == '':
            flash('No selected file', 'warning')
            return redirect(url_for('job_detail', job_id=job_id))
        filename = secure_filename(f"{current_user.id}_{int(datetime.utcnow().timestamp())}_{resume.filename}")
        save_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        resume.save(save_path)
        cover = request.form.get('cover_letter', '')
        application = Application(job_id=job.id, candidate_id=current_user.id, resume_filename=filename, cover_letter=cover)
        db.session.add(application)
        db.session.commit()
        flash('Application submitted', 'success')
        return redirect(url_for('candidate_dashboard'))
    return render_template('job_detail.html', job=job)

# View resume (download)
@app.route('/uploads/<path:filename>')
@login_required
def uploaded_file(filename):
    # Basic access control: only employers or applicant can download
    app_obj = Application.query.filter_by(resume_filename=filename).first()
    if not app_obj:
        flash('File not found', 'danger')
        return redirect(url_for('index'))
    if current_user.role == 'employer' and app_obj.job.employer_id == current_user.id:
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename, as_attachment=True)
    if current_user.id == app_obj.candidate_id:
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename, as_attachment=True)
    flash('Not authorized', 'danger')
    return redirect(url_for('index'))

# Candidate dashboard
@app.route('/dashboard/candidate')
@login_required
def candidate_dashboard():
    if current_user.role != 'candidate':
        flash('Not a candidate account', 'warning')
        return redirect(url_for('index'))
    applications = Application.query.filter_by(candidate_id=current_user.id).order_by(Application.applied_at.desc()).all()
    return render_template('candidate_dashboard.html', applications=applications)

# Employer dashboard
@app.route('/dashboard/employer')
@login_required
def employer_dashboard():
    if current_user.role != 'employer':
        flash('Not an employer account', 'warning')
        return redirect(url_for('index'))
    jobs = Job.query.filter_by(employer_id=current_user.id).order_by(Job.posted_at.desc()).all()
    return render_template('employer_dashboard.html', jobs=jobs)

# View applicants for a job (employer only)
@app.route('/job/<int:job_id>/applicants')
@login_required
def view_applicants(job_id):
    job = Job.query.get_or_404(job_id)
    if current_user.role != 'employer' or job.employer_id != current_user.id:
        flash('Not authorized', 'danger')
        return redirect(url_for('index'))
    return render_template('job_detail.html', job=job, show_applicants=True)

# Seed route (DEV only) - removes all data and creates sample users/jobs
@app.route('/seed')
def seed():
    # CAREFUL: This drops data — only use in dev
    db.drop_all()
    db.create_all()
    # create employer
    e = User(name='ACME Corp', email='employer@acme.com', role='employer')
    e.set_password('password')
    c = User(name='Demo Candidate', email='candidate@demo.com', role='candidate')
    c.set_password('password')
    db.session.add_all([e, c])
    db.session.commit()
    job1 = Job(title='Backend Python Developer', description='Work on APIs and backend systems', location='Remote', job_type='Full-time', employer_id=e.id)
    job2 = Job(title='Frontend Developer', description='React, HTML, CSS', location='Delhi', job_type='Contract', employer_id=e.id)
    db.session.add_all([job1, job2])
    db.session.commit()
    return "Seeded DB with sample employer and candidate. Login with employer@acme.com / password and candidate@demo.com / password"



# Run
if __name__ == '__main__':
    # ensure DB created
    with app.app_context():
        db.create_all()
    app.run(debug=True)

