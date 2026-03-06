"""
membership/routes.py – Membership / Subscription System
Module 7: Basic (Free) vs Premium plan, simulated payment
"""

from datetime import datetime, timedelta
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import Membership

membership_bp = Blueprint('membership', __name__)

# Plan prices (simulated – no real payment)
PLANS = {
    'basic'  : {'name': 'Basic',   'price': 0,   'duration_days': None},
    'premium': {'name': 'Premium', 'price': 999,  'duration_days': 30},
}

PREMIUM_FEATURES = [
    'Highlighted profile in search results',
    'Resume priority ranking',
    'Direct Apply (one-click apply)',
    'View recruiter contact details',
    'Unlimited job applications',
    'Priority customer support',
]


# ── Membership Plans Page ─────────────────────
@membership_bp.route('/')
@login_required
def index():
    """Show membership plans."""
    membership = Membership.query.filter_by(user_id=current_user.id).first()
    return render_template('membership/index.html',
                           membership=membership,
                           plans=PLANS,
                           premium_features=PREMIUM_FEATURES)


# ── Upgrade to Premium (Simulated Payment) ────
@membership_bp.route('/upgrade', methods=['GET', 'POST'])
@login_required
def upgrade():
    """Simulate payment and upgrade user to Premium."""
    if request.method == 'POST':
        # Simulate payment fields (no real payment processing)
        card_number = request.form.get('card_number', '')
        card_name   = request.form.get('card_name', '')
        expiry      = request.form.get('expiry', '')
        cvv         = request.form.get('cvv', '')

        # Basic mock validation
        if not card_number or not card_name or not expiry or not cvv:
            flash('Please fill in all payment details.', 'danger')
            return render_template('membership/upgrade.html')

        # Update or create membership record
        membership = Membership.query.filter_by(user_id=current_user.id).first()
        if membership:
            membership.plan       = 'premium'
            membership.started_at = datetime.now()
            membership.expires_at = datetime.now() + timedelta(days=30)
        else:
            membership = Membership(
                user_id    = current_user.id,
                plan       = 'premium',
                started_at = datetime.now(),
                expires_at = datetime.now() + timedelta(days=30)
            )
            db.session.add(membership)

        db.session.commit()
        flash('Payment successful! You are now a Premium member for 30 days.', 'success')
        return redirect(url_for('membership.index'))

    return render_template('membership/upgrade.html', plans=PLANS)


# ── Downgrade to Basic ────────────────────────
@membership_bp.route('/downgrade', methods=['POST'])
@login_required
def downgrade():
    """Downgrade back to Basic plan."""
    membership = Membership.query.filter_by(user_id=current_user.id).first()
    if membership:
        membership.plan       = 'basic'
        membership.expires_at = None
        db.session.commit()

    flash('You have been downgraded to the Basic plan.', 'info')
    return redirect(url_for('membership.index'))
