"""
main.py – Homepage and main routes
"""

from flask import Blueprint, render_template, request
from app.models import Job

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    """Homepage: show featured/approved jobs."""
    featured_jobs = Job.query.filter_by(is_approved=True, is_active=True)\
                             .order_by(Job.created_at.desc()).limit(6).all()
    return render_template('index.html', featured_jobs=featured_jobs)


@main_bp.route('/about')
def about():
    return render_template('about.html')
