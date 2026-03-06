import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_mail import Mail
from config import Config

# Initialize extensions (not yet tied to app)
db = SQLAlchemy()
login_manager = LoginManager()
mail = Mail()


def create_app(config_class=Config):
    """Application factory – creates and configures the Flask app."""
    app = Flask(__name__, template_folder='../templates', static_folder='../static')
    app.config.from_object(config_class)

    # Create upload folder if it doesn't exist
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    # Bind extensions to the app
    db.init_app(app)
    mail.init_app(app)

    # Configure Flask-Login
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'          # redirect to login if not authenticated
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'warning'

    # Register Blueprints (modular structure)
    from app.auth.routes import auth_bp
    from app.seeker.routes import seeker_bp
    from app.employer.routes import employer_bp
    from app.jobs.routes import jobs_bp
    from app.admin.routes import admin_bp
    from app.notifications.routes import notifications_bp
    from app.membership.routes import membership_bp

    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(seeker_bp, url_prefix='/seeker')
    app.register_blueprint(employer_bp, url_prefix='/employer')
    app.register_blueprint(jobs_bp, url_prefix='/jobs')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(notifications_bp, url_prefix='/notifications')
    app.register_blueprint(membership_bp, url_prefix='/membership')

    # Register main (homepage) routes
    from app.main import main_bp
    app.register_blueprint(main_bp)

    # Create all database tables
    with app.app_context():
        db.create_all()
        _seed_data()  # insert sample data on first run

    return app


def _seed_data():
    """Insert sample admin user and demo data on first run."""
    from app.models import User, Job, Membership
    from werkzeug.security import generate_password_hash

    # Only seed if no users exist
    if User.query.first():
        return

    # Create admin user
    admin = User(
        name='Admin User',
        email='admin@talenttrack.com',
        password=generate_password_hash('admin123'),
        role='admin'
    )

    # Create a sample employer
    employer = User(
        name='TechCorp HR',
        email='employer@demo.com',
        password=generate_password_hash('employer123'),
        role='employer'
    )

    # Create a sample job seeker
    seeker = User(
        name='John Doe',
        email='seeker@demo.com',
        password=generate_password_hash('seeker123'),
        role='seeker'
    )

    db.session.add_all([admin, employer, seeker])
    db.session.commit()

    # Create employer profile
    from app.models import EmployerProfile, SeekerProfile
    emp_profile = EmployerProfile(
        user_id=employer.id,
        company_name='TechCorp Solutions',
        company_description='A leading technology company building innovative solutions.',
        website='https://techcorp.example.com',
        location='New York, USA',
        industry='Information Technology'
    )

    seek_profile = SeekerProfile(
        user_id=seeker.id,
        headline='Aspiring Software Developer',
        skills='Python, JavaScript, HTML, CSS',
        education='B.Tech Computer Science',
        experience='1 year internship at XYZ',
        location='New York, USA'
    )

    db.session.add_all([emp_profile, seek_profile])
    db.session.commit()

    # Create sample jobs
    sample_jobs = [
        Job(
            employer_id=employer.id,
            title='Python Developer',
            description='We are looking for a Python developer with Flask/Django experience.',
            requirements='Python, Flask, REST APIs, SQL',
            location='New York, USA',
            salary_min=50000,
            salary_max=80000,
            job_type='Full-time',
            category='Software Development',
            is_approved=True
        ),
        Job(
            employer_id=employer.id,
            title='Frontend Developer',
            description='Join our team as a Frontend Developer working with React and Bootstrap.',
            requirements='HTML, CSS, JavaScript, React, Bootstrap',
            location='Remote',
            salary_min=40000,
            salary_max=70000,
            job_type='Remote',
            category='Web Development',
            is_approved=True
        ),
        Job(
            employer_id=employer.id,
            title='Data Analyst (Part-time)',
            description='Analyze business data and create reports.',
            requirements='Excel, SQL, Python, Data Visualization',
            location='Los Angeles, USA',
            salary_min=25000,
            salary_max=40000,
            job_type='Part-time',
            category='Data & Analytics',
            is_approved=True
        ),
    ]

    db.session.add_all(sample_jobs)

    # Create memberships for demo users
    basic_membership = Membership(user_id=seeker.id, plan='basic')
    db.session.add(basic_membership)

    db.session.commit()
