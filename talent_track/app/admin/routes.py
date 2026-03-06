"""
admin/routes.py – Admin Control Panel
Module 5: Manage users, approve jobs, analytics dashboard
"""

from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import User, Job, Application, Notification

admin_bp = Blueprint('admin', __name__)


def admin_required(f):
    """Decorator: only allow admin users."""
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Access denied. Admins only.', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated


# ── Admin Dashboard ───────────────────────────
@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    """Admin dashboard with site-wide analytics."""
    stats = {
        'total_users'       : User.query.count(),
        'total_seekers'     : User.query.filter_by(role='seeker').count(),
        'total_employers'   : User.query.filter_by(role='employer').count(),
        'total_jobs'        : Job.query.count(),
        'active_jobs'       : Job.query.filter_by(is_active=True, is_approved=True).count(),
        'pending_jobs'      : Job.query.filter_by(is_approved=False, is_active=True).count(),
        'total_applications': Application.query.count(),
        'blocked_users'     : User.query.filter_by(is_blocked=True).count(),
    }

    recent_users = User.query.order_by(User.created_at.desc()).limit(5).all()
    pending_jobs = Job.query.filter_by(is_approved=False, is_active=True)\
                            .order_by(Job.created_at.desc()).all()

    return render_template('admin/dashboard.html',
                           stats=stats,
                           recent_users=recent_users,
                           pending_jobs=pending_jobs)


# ── Manage All Users ──────────────────────────
@admin_bp.route('/users')
@login_required
@admin_required
def users():
    """List all users."""
    role   = request.args.get('role', '')
    search = request.args.get('search', '')

    query = User.query
    if role:
        query = query.filter_by(role=role)
    if search:
        query = query.filter(
            User.name.ilike(f'%{search}%') | User.email.ilike(f'%{search}%')
        )

    all_users = query.order_by(User.created_at.desc()).all()
    return render_template('admin/users.html', users=all_users, role=role, search=search)


# ── Block / Unblock User ──────────────────────
@admin_bp.route('/users/<int:user_id>/toggle-block', methods=['POST'])
@login_required
@admin_required
def toggle_block(user_id):
    """Block or unblock a user."""
    user = User.query.get_or_404(user_id)

    if user.role == 'admin':
        flash('Cannot block an admin user.', 'danger')
        return redirect(url_for('admin.users'))

    user.is_blocked = not user.is_blocked
    action = 'blocked' if user.is_blocked else 'unblocked'
    db.session.commit()

    flash(f'User "{user.name}" has been {action}.', 'success')
    return redirect(url_for('admin.users'))


# ── All Jobs ──────────────────────────────────
@admin_bp.route('/jobs')
@login_required
@admin_required
def jobs():
    """View all jobs (pending, approved, inactive)."""
    status = request.args.get('status', '')
    query  = Job.query

    if status == 'pending':
        query = query.filter_by(is_approved=False, is_active=True)
    elif status == 'approved':
        query = query.filter_by(is_approved=True, is_active=True)
    elif status == 'inactive':
        query = query.filter_by(is_active=False)

    all_jobs = query.order_by(Job.created_at.desc()).all()
    return render_template('admin/jobs.html', jobs=all_jobs, status=status)


# ── Approve Job ───────────────────────────────
@admin_bp.route('/jobs/<int:job_id>/approve', methods=['POST'])
@login_required
@admin_required
def approve_job(job_id):
    """Approve a pending job post."""
    job = Job.query.get_or_404(job_id)
    job.is_approved = True
    db.session.commit()

    # Notify the employer
    notif = Notification(
        user_id=job.employer_id,
        message=f'Your job post "{job.title}" has been approved and is now live!'
    )
    db.session.add(notif)
    db.session.commit()

    flash(f'Job "{job.title}" approved!', 'success')
    return redirect(url_for('admin.jobs', status='pending'))


# ── Reject / Delete Job ───────────────────────
@admin_bp.route('/jobs/<int:job_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_job(job_id):
    """Delete a job post."""
    job = Job.query.get_or_404(job_id)

    # Notify employer
    notif = Notification(
        user_id=job.employer_id,
        message=f'Your job post "{job.title}" has been removed by admin.'
    )
    db.session.add(notif)
    db.session.delete(job)
    db.session.commit()

    flash(f'Job deleted.', 'success')
    return redirect(url_for('admin.jobs'))


# ── Delete User ───────────────────────────────
@admin_bp.route('/users/<int:user_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_user(user_id):
    """Permanently delete a user."""
    user = User.query.get_or_404(user_id)

    if user.role == 'admin':
        flash('Cannot delete an admin user.', 'danger')
        return redirect(url_for('admin.users'))

    db.session.delete(user)
    db.session.commit()
    flash(f'User "{user.name}" deleted.', 'success')
    return redirect(url_for('admin.users'))
