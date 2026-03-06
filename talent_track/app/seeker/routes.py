"""
seeker/routes.py – Job Seeker Features
Module 2: Profile, Resume Upload, Browse Jobs, Apply, Application Status
"""

import os
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from app import db
from app.models import SeekerProfile, Job, Application, Notification

seeker_bp = Blueprint('seeker', __name__)


def seeker_required(f):
    """Decorator: only allow job seekers to access this route."""
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'seeker':
            flash('Access denied. Seekers only.', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated


def allowed_file(filename):
    """Check if uploaded file has an allowed extension."""
    allowed = current_app.config['ALLOWED_EXTENSIONS']
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed


# ── Dashboard ─────────────────────────────────
@seeker_bp.route('/dashboard')
@login_required
@seeker_required
def dashboard():
    """Seeker dashboard: show application summary."""
    applications = Application.query.filter_by(seeker_id=current_user.id)\
                                    .order_by(Application.applied_at.desc()).all()

    # Count by status
    stats = {
        'total'      : len(applications),
        'pending'    : sum(1 for a in applications if a.status == 'pending'),
        'shortlisted': sum(1 for a in applications if a.status == 'shortlisted'),
        'rejected'   : sum(1 for a in applications if a.status == 'rejected'),
    }
    return render_template('seeker/dashboard.html', applications=applications, stats=stats)


# ── View / Edit Profile ───────────────────────
@seeker_bp.route('/profile', methods=['GET', 'POST'])
@login_required
@seeker_required
def profile():
    """View and update seeker profile."""
    profile = SeekerProfile.query.filter_by(user_id=current_user.id).first_or_404()

    if request.method == 'POST':
        profile.headline   = request.form.get('headline', '')
        profile.bio        = request.form.get('bio', '')
        profile.skills     = request.form.get('skills', '')
        profile.education  = request.form.get('education', '')
        profile.experience = request.form.get('experience', '')
        profile.location   = request.form.get('location', '')
        profile.phone      = request.form.get('phone', '')
        profile.linkedin   = request.form.get('linkedin', '')

        # Handle resume upload
        file = request.files.get('resume')
        if file and file.filename:
            if allowed_file(file.filename):
                filename = secure_filename(f"resume_{current_user.id}_{file.filename}")
                save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
                file.save(save_path)
                profile.resume_file = filename
                flash('Resume uploaded successfully.', 'success')
            else:
                flash('Only PDF, DOC, DOCX files are allowed.', 'danger')
                return redirect(url_for('seeker.profile'))

        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('seeker.profile'))

    return render_template('seeker/profile.html', profile=profile)


# ── Browse Available Jobs ─────────────────────
@seeker_bp.route('/jobs')
@login_required
@seeker_required
def browse_jobs():
    """Show all approved active jobs with search & filter."""
    query    = request.args.get('q', '')
    location = request.args.get('location', '')
    job_type = request.args.get('job_type', '')
    category = request.args.get('category', '')

    jobs_query = Job.query.filter_by(is_approved=True, is_active=True)

    if query:
        jobs_query = jobs_query.filter(
            Job.title.ilike(f'%{query}%') |
            Job.description.ilike(f'%{query}%') |
            Job.requirements.ilike(f'%{query}%')
        )
    if location:
        jobs_query = jobs_query.filter(Job.location.ilike(f'%{location}%'))
    if job_type:
        jobs_query = jobs_query.filter_by(job_type=job_type)
    if category:
        jobs_query = jobs_query.filter(Job.category.ilike(f'%{category}%'))

    jobs = jobs_query.order_by(Job.created_at.desc()).all()

    # Jobs the seeker already applied to
    applied_ids = {a.job_id for a in Application.query.filter_by(seeker_id=current_user.id).all()}

    return render_template('seeker/browse_jobs.html', jobs=jobs, applied_ids=applied_ids,
                           query=query, location=location, job_type=job_type, category=category)


# ── Job Detail ────────────────────────────────
@seeker_bp.route('/jobs/<int:job_id>')
@login_required
@seeker_required
def job_detail(job_id):
    """Show full details of a single job."""
    job = Job.query.filter_by(id=job_id, is_approved=True, is_active=True).first_or_404()
    already_applied = Application.query.filter_by(seeker_id=current_user.id, job_id=job_id).first()
    return render_template('seeker/job_detail.html', job=job, already_applied=already_applied)


# ── Apply for a Job ───────────────────────────
@seeker_bp.route('/apply/<int:job_id>', methods=['GET', 'POST'])
@login_required
@seeker_required
def apply(job_id):
    """Submit application for a job."""
    job = Job.query.filter_by(id=job_id, is_approved=True, is_active=True).first_or_404()

    # Prevent duplicate applications
    if Application.query.filter_by(seeker_id=current_user.id, job_id=job_id).first():
        flash('You have already applied for this job.', 'warning')
        return redirect(url_for('seeker.browse_jobs'))

    if request.method == 'POST':
        cover_letter = request.form.get('cover_letter', '')
        application  = Application(
            job_id=job_id,
            seeker_id=current_user.id,
            cover_letter=cover_letter,
            status='pending'
        )
        db.session.add(application)

        # Notify the seeker
        notif = Notification(
            user_id=current_user.id,
            message=f'Your application for "{job.title}" has been submitted successfully.'
        )
        # Notify the employer
        employer_notif = Notification(
            user_id=job.employer_id,
            message=f'{current_user.name} has applied for your job "{job.title}".'
        )
        db.session.add_all([notif, employer_notif])
        db.session.commit()

        flash(f'Application submitted for "{job.title}"!', 'success')
        return redirect(url_for('seeker.dashboard'))

    return render_template('seeker/apply.html', job=job)


# ── Application Status ────────────────────────
@seeker_bp.route('/applications')
@login_required
@seeker_required
def applications():
    """Show all applications with their status."""
    status_filter = request.args.get('status', '')
    apps_query = Application.query.filter_by(seeker_id=current_user.id)

    if status_filter:
        apps_query = apps_query.filter_by(status=status_filter)

    apps = apps_query.order_by(Application.applied_at.desc()).all()
    return render_template('seeker/applications.html', applications=apps, status_filter=status_filter)
