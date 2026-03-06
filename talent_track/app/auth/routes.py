"""
auth/routes.py – Registration, Login, Logout
Module 1: User Authentication & Authorization
"""

from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from app import db
from app.models import User, SeekerProfile, EmployerProfile, Membership

auth_bp = Blueprint('auth', __name__)


# ── Register ─────────────────────────────────
@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """Handle new user registration."""
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    if request.method == 'POST':
        name     = request.form.get('name', '').strip()
        email    = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm  = request.form.get('confirm_password', '')
        role     = request.form.get('role', 'seeker')

        # Basic validation
        if not name or not email or not password:
            flash('All fields are required.', 'danger')
            return render_template('auth/register.html')

        if password != confirm:
            flash('Passwords do not match.', 'danger')
            return render_template('auth/register.html')

        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'danger')
            return render_template('auth/register.html')

        # Check if email already exists
        if User.query.filter_by(email=email).first():
            flash('Email already registered. Please login.', 'warning')
            return redirect(url_for('auth.login'))

        # Create new user with hashed password
        user = User(
            name=name,
            email=email,
            password=generate_password_hash(password),
            role=role
        )
        db.session.add(user)
        db.session.flush()  # get user.id before commit

        # Create empty profile based on role
        if role == 'seeker':
            profile = SeekerProfile(user_id=user.id)
            membership = Membership(user_id=user.id, plan='basic')
            db.session.add_all([profile, membership])
        elif role == 'employer':
            profile = EmployerProfile(user_id=user.id)
            db.session.add(profile)

        db.session.commit()
        flash(f'Account created successfully! Welcome, {name}.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/register.html')


# ── Login ─────────────────────────────────────
@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Handle user login and role-based redirect."""
    if current_user.is_authenticated:
        return _dashboard_redirect(current_user.role)

    if request.method == 'POST':
        email    = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        user = User.query.filter_by(email=email).first()

        if not user or not check_password_hash(user.password, password):
            flash('Invalid email or password.', 'danger')
            return render_template('auth/login.html')

        if user.is_blocked:
            flash('Your account has been blocked. Contact admin.', 'danger')
            return render_template('auth/login.html')

        login_user(user)
        flash(f'Welcome back, {user.name}!', 'success')

        # Redirect to originally requested page or role dashboard
        next_page = request.args.get('next')
        return redirect(next_page or _dashboard_redirect_url(user.role))

    return render_template('auth/login.html')


# ── Logout ────────────────────────────────────
@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))


# ── Helper functions ──────────────────────────
def _dashboard_redirect_url(role):
    """Return the URL for a role's dashboard."""
    if role == 'seeker':
        return url_for('seeker.dashboard')
    elif role == 'employer':
        return url_for('employer.dashboard')
    elif role == 'admin':
        return url_for('admin.dashboard')
    return url_for('main.index')


def _dashboard_redirect(role):
    """Redirect response to role's dashboard."""
    return redirect(_dashboard_redirect_url(role))
