"""
employer/routes.py – Employer Features
Module 3: Company Profile, Post/Edit/Delete Jobs, View Applicants, Update Status
"""

from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import EmployerProfile, Job, Application, Notification, User, SeekerProfile

employer_bp = Blueprint('employer', __name__)


def employer_required(f):
    """Decorator: only allow employers."""
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'employer':
            flash('Access denied. Employers only.', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated


# ── Dashboard ─────────────────────────────────
@employer_bp.route('/dashboard')
@login_required
@employer_required
def dashboard():
    """Employer dashboard: job stats and recent activity."""
    jobs  = Job.query.filter_by(employer_id=current_user.id).order_by(Job.created_at.desc()).all()
    stats = {
        'total_jobs'       : len(jobs),
        'active_jobs'      : sum(1 for j in jobs if j.is_active and j.is_approved),
        'pending_approval' : sum(1 for j in jobs if not j.is_approved),
        'total_applicants' : Application.query.join(Job).filter(Job.employer_id == current_user.id).count(),
    }
    return render_template('employer/dashboard.html', jobs=jobs, stats=stats)


# ── Company Profile ───────────────────────────
@employer_bp.route('/profile', methods=['GET', 'POST'])
@login_required
@employer_required
def profile():
    """View and edit company profile."""
    profile = EmployerProfile.query.filter_by(user_id=current_user.id).first_or_404()

    if request.method == 'POST':
        profile.company_name        = request.form.get('company_name', '')
        profile.company_description = request.form.get('company_description', '')
        profile.website             = request.form.get('website', '')
        profile.location            = request.form.get('location', '')
        profile.industry            = request.form.get('industry', '')
        profile.company_size        = request.form.get('company_size', '')

        db.session.commit()
        flash('Company profile updated!', 'success')
        return redirect(url_for('employer.profile'))

    return render_template('employer/profile.html', profile=profile)


# ── Post New Job ──────────────────────────────
@employer_bp.route('/jobs/new', methods=['GET', 'POST'])
@login_required
@employer_required
def post_job():
    """Post a new job listing."""
    if request.method == 'POST':
        title        = request.form.get('title', '').strip()
        description  = request.form.get('description', '').strip()
        requirements = request.form.get('requirements', '')
        location     = request.form.get('location', '')
        salary_min   = request.form.get('salary_min', 0) or 0
        salary_max   = request.form.get('salary_max', 0) or 0
        job_type     = request.form.get('job_type', 'Full-time')
        category     = request.form.get('category', '')

        if not title or not description:
            flash('Job title and description are required.', 'danger')
            return render_template('employer/post_job.html')

        job = Job(
            employer_id  = current_user.id,
            title        = title,
            description  = description,
            requirements = requirements,
            location     = location,
            salary_min   = int(salary_min),
            salary_max   = int(salary_max),
            job_type     = job_type,
            category     = category,
            is_approved  = False   # Admin must approve
        )
        db.session.add(job)
        db.session.commit()
        flash('Job posted! It will appear after admin approval.', 'success')
        return redirect(url_for('employer.dashboard'))

    return render_template('employer/post_job.html')


# ── Edit Job ──────────────────────────────────
@employer_bp.route('/jobs/<int:job_id>/edit', methods=['GET', 'POST'])
@login_required
@employer_required
def edit_job(job_id):
    """Edit an existing job."""
    job = Job.query.filter_by(id=job_id, employer_id=current_user.id).first_or_404()

    if request.method == 'POST':
        job.title        = request.form.get('title', job.title)
        job.description  = request.form.get('description', job.description)
        job.requirements = request.form.get('requirements', '')
        job.location     = request.form.get('location', '')
        job.salary_min   = int(request.form.get('salary_min', 0) or 0)
        job.salary_max   = int(request.form.get('salary_max', 0) or 0)
        job.job_type     = request.form.get('job_type', 'Full-time')
        job.category     = request.form.get('category', '')
        job.is_approved  = False   # re-approval needed after edit

        db.session.commit()
        flash('Job updated. Pending admin re-approval.', 'success')
        return redirect(url_for('employer.dashboard'))

    return render_template('employer/edit_job.html', job=job)


# ── Delete Job ────────────────────────────────
@employer_bp.route('/jobs/<int:job_id>/delete', methods=['POST'])
@login_required
@employer_required
def delete_job(job_id):
    """Delete a job listing."""
    job = Job.query.filter_by(id=job_id, employer_id=current_user.id).first_or_404()
    db.session.delete(job)
    db.session.commit()
    flash('Job deleted successfully.', 'success')
    return redirect(url_for('employer.dashboard'))


# ── View Applicants for a Job ─────────────────
@employer_bp.route('/jobs/<int:job_id>/applicants')
@login_required
@employer_required
def view_applicants(job_id):
    """View all applicants for a specific job."""
    job = Job.query.filter_by(id=job_id, employer_id=current_user.id).first_or_404()
    applications = Application.query.filter_by(job_id=job_id)\
                                    .order_by(Application.applied_at.desc()).all()
    return render_template('employer/applicants.html', job=job, applications=applications)


# ── Update Application Status ─────────────────
@employer_bp.route('/application/<int:app_id>/status', methods=['POST'])
@login_required
@employer_required
def update_status(app_id):
    """Update the status of an application (shortlist/reject/pending)."""
    application = Application.query.get_or_404(app_id)

    # Make sure the job belongs to this employer
    job = Job.query.filter_by(id=application.job_id, employer_id=current_user.id).first_or_404()

    new_status = request.form.get('status')
    if new_status in ('pending', 'shortlisted', 'rejected'):
        application.status = new_status
        db.session.commit()

        # Notify the seeker about status change
        msg_map = {
            'shortlisted': f'Congratulations! You have been shortlisted for "{job.title}".',
            'rejected'   : f'Update: Your application for "{job.title}" was not selected.',
            'pending'    : f'Your application for "{job.title}" is under review.',
        }
        notif = Notification(
            user_id = application.seeker_id,
            message = msg_map[new_status]
        )
        db.session.add(notif)
        db.session.commit()

        flash(f'Application status updated to "{new_status}".', 'success')

    return redirect(url_for('employer.view_applicants', job_id=application.job_id))


# ── View Seeker Profile (Premium feature) ─────
@employer_bp.route('/seeker/<int:seeker_id>/profile')
@login_required
@employer_required
def view_seeker_profile(seeker_id):
    """View a seeker's full profile."""
    seeker = User.query.filter_by(id=seeker_id, role='seeker').first_or_404()
    profile = SeekerProfile.query.filter_by(user_id=seeker_id).first_or_404()
    return render_template('employer/seeker_profile.html', seeker=seeker, profile=profile)
