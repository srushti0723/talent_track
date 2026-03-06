"""
models.py – All database models for Talent Track
Each class maps to a database table via SQLAlchemy ORM.
"""

from datetime import datetime
from flask_login import UserMixin
from app import db, login_manager


# ──────────────────────────────────────────────
# Flask-Login: load user from session
# ──────────────────────────────────────────────
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ──────────────────────────────────────────────
# Table 1: users
# ──────────────────────────────────────────────
class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id         = db.Column(db.Integer, primary_key=True)
    name       = db.Column(db.String(100), nullable=False)
    email      = db.Column(db.String(120), unique=True, nullable=False)
    password   = db.Column(db.String(256), nullable=False)
    role       = db.Column(db.String(20), nullable=False)  # 'seeker', 'employer', 'admin'
    is_blocked = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    seeker_profile   = db.relationship('SeekerProfile',   backref='user', uselist=False, cascade='all, delete-orphan')
    employer_profile = db.relationship('EmployerProfile', backref='user', uselist=False, cascade='all, delete-orphan')
    jobs             = db.relationship('Job', backref='employer', lazy=True, cascade='all, delete-orphan')
    applications     = db.relationship('Application', backref='seeker', lazy=True, cascade='all, delete-orphan')
    notifications    = db.relationship('Notification', backref='user', lazy=True, cascade='all, delete-orphan')
    membership       = db.relationship('Membership', backref='user', uselist=False, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<User {self.email} ({self.role})>'


# ──────────────────────────────────────────────
# Table 2: seeker_profiles
# ──────────────────────────────────────────────
class SeekerProfile(db.Model):
    __tablename__ = 'seeker_profiles'

    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    headline    = db.Column(db.String(200))
    bio         = db.Column(db.Text)
    skills      = db.Column(db.Text)      # comma-separated
    education   = db.Column(db.Text)
    experience  = db.Column(db.Text)
    location    = db.Column(db.String(100))
    resume_file = db.Column(db.String(200))   # filename of uploaded resume
    phone       = db.Column(db.String(20))
    linkedin    = db.Column(db.String(200))
    updated_at  = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f'<SeekerProfile user_id={self.user_id}>'


# ──────────────────────────────────────────────
# Table 3: employer_profiles
# ──────────────────────────────────────────────
class EmployerProfile(db.Model):
    __tablename__ = 'employer_profiles'

    id                  = db.Column(db.Integer, primary_key=True)
    user_id             = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    company_name        = db.Column(db.String(150))
    company_description = db.Column(db.Text)
    website             = db.Column(db.String(200))
    location            = db.Column(db.String(100))
    industry            = db.Column(db.String(100))
    company_size        = db.Column(db.String(50))
    updated_at          = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f'<EmployerProfile {self.company_name}>'


# ──────────────────────────────────────────────
# Table 4: jobs
# ──────────────────────────────────────────────
class Job(db.Model):
    __tablename__ = 'jobs'

    id           = db.Column(db.Integer, primary_key=True)
    employer_id  = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title        = db.Column(db.String(150), nullable=False)
    description  = db.Column(db.Text, nullable=False)
    requirements = db.Column(db.Text)
    location     = db.Column(db.String(100))
    salary_min   = db.Column(db.Integer)
    salary_max   = db.Column(db.Integer)
    job_type     = db.Column(db.String(50))     # Full-time, Part-time, Remote
    category     = db.Column(db.String(100))
    is_approved  = db.Column(db.Boolean, default=False)
    is_active    = db.Column(db.Boolean, default=True)
    created_at   = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    applications = db.relationship('Application', backref='job', lazy=True, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Job {self.title}>'


# ──────────────────────────────────────────────
# Table 5: applications
# ──────────────────────────────────────────────
class Application(db.Model):
    __tablename__ = 'applications'

    id           = db.Column(db.Integer, primary_key=True)
    job_id       = db.Column(db.Integer, db.ForeignKey('jobs.id'), nullable=False)
    seeker_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    cover_letter = db.Column(db.Text)
    status       = db.Column(db.String(20), default='pending')  # pending, shortlisted, rejected
    applied_at   = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at   = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f'<Application job={self.job_id} seeker={self.seeker_id} status={self.status}>'


# ──────────────────────────────────────────────
# Table 6: notifications
# ──────────────────────────────────────────────
class Notification(db.Model):
    __tablename__ = 'notifications'

    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    message    = db.Column(db.Text, nullable=False)
    is_read    = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Notification user={self.user_id} read={self.is_read}>'


# ──────────────────────────────────────────────
# Table 7: memberships
# ──────────────────────────────────────────────
class Membership(db.Model):
    __tablename__ = 'memberships'

    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    plan       = db.Column(db.String(20), default='basic')   # 'basic' or 'premium'
    started_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, nullable=True)   # None = never expires (basic)

    def is_premium(self):
        """Returns True if user has an active premium plan."""
        if self.plan == 'premium':
            if self.expires_at is None:
                return True
            return datetime.utcnow() < self.expires_at
        return False

    def __repr__(self):
        return f'<Membership user={self.user_id} plan={self.plan}>'
