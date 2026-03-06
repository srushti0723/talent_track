"""
jobs/routes.py – Public Job Search & Filtering
Module 4: Search by title/keyword/category, filter by location/salary/type
"""

from flask import Blueprint, render_template, request, jsonify
from app.models import Job

jobs_bp = Blueprint('jobs', __name__)

# Available job categories (for dropdown)
JOB_CATEGORIES = [
    'Software Development', 'Web Development', 'Data & Analytics',
    'Design & UX', 'Marketing', 'Sales', 'Finance', 'Human Resources',
    'Customer Service', 'Healthcare', 'Education', 'Other'
]

JOB_TYPES = ['Full-time', 'Part-time', 'Remote', 'Contract', 'Internship']


# ── Job Listing / Search Page ─────────────────
@jobs_bp.route('/')
def list_jobs():
    """Public job search page with filters."""
    query      = request.args.get('q', '')
    location   = request.args.get('location', '')
    job_type   = request.args.get('job_type', '')
    category   = request.args.get('category', '')
    salary_min = request.args.get('salary_min', '')
    salary_max = request.args.get('salary_max', '')

    jobs_query = Job.query.filter_by(is_approved=True, is_active=True)

    # Search filter
    if query:
        jobs_query = jobs_query.filter(
            Job.title.ilike(f'%{query}%') |
            Job.description.ilike(f'%{query}%') |
            Job.category.ilike(f'%{query}%')
        )

    # Location filter
    if location:
        jobs_query = jobs_query.filter(Job.location.ilike(f'%{location}%'))

    # Job type filter
    if job_type:
        jobs_query = jobs_query.filter_by(job_type=job_type)

    # Category filter
    if category:
        jobs_query = jobs_query.filter(Job.category.ilike(f'%{category}%'))

    # Salary range filter
    if salary_min:
        jobs_query = jobs_query.filter(Job.salary_min >= int(salary_min))
    if salary_max:
        jobs_query = jobs_query.filter(Job.salary_max <= int(salary_max))

    jobs = jobs_query.order_by(Job.created_at.desc()).all()

    return render_template('jobs/list.html',
                           jobs=jobs,
                           query=query,
                           location=location,
                           job_type=job_type,
                           category=category,
                           salary_min=salary_min,
                           salary_max=salary_max,
                           job_types=JOB_TYPES,
                           categories=JOB_CATEGORIES)


# ── Single Job Detail (Public) ─────────────────
@jobs_bp.route('/<int:job_id>')
def job_detail(job_id):
    """Public view of a job detail page."""
    job = Job.query.filter_by(id=job_id, is_approved=True, is_active=True).first_or_404()
    return render_template('jobs/detail.html', job=job)


# ── AJAX Live Search Endpoint ─────────────────
@jobs_bp.route('/search-ajax')
def search_ajax():
    """Return JSON results for live search (AJAX)."""
    query = request.args.get('q', '').strip()
    if len(query) < 2:
        return jsonify([])

    results = Job.query.filter(
        Job.is_approved == True,
        Job.is_active   == True,
        Job.title.ilike(f'%{query}%')
    ).limit(8).all()

    data = [{'id': j.id, 'title': j.title, 'location': j.location,
             'job_type': j.job_type} for j in results]
    return jsonify(data)
