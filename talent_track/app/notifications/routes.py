"""
notifications/routes.py – Notification System
Module 6: View notifications, mark as read, unread badge count
"""

from flask import Blueprint, render_template, redirect, url_for, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import Notification

notifications_bp = Blueprint('notifications', __name__)


# ── View All Notifications ────────────────────
@notifications_bp.route('/')
@login_required
def index():
    """Show all notifications for the current user."""
    notifs = Notification.query.filter_by(user_id=current_user.id)\
                               .order_by(Notification.created_at.desc()).all()

    # Mark all as read when user visits the page
    for n in notifs:
        n.is_read = True
    db.session.commit()

    return render_template('notifications/index.html', notifications=notifs)


# ── Mark Single Notification as Read ─────────
@notifications_bp.route('/<int:notif_id>/read', methods=['POST'])
@login_required
def mark_read(notif_id):
    """Mark a single notification as read."""
    notif = Notification.query.filter_by(id=notif_id, user_id=current_user.id).first_or_404()
    notif.is_read = True
    db.session.commit()
    return redirect(url_for('notifications.index'))


# ── Unread Count (JSON – for navbar badge) ────
@notifications_bp.route('/unread-count')
@login_required
def unread_count():
    """Return JSON count of unread notifications (used by navbar badge)."""
    count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    return jsonify({'count': count})


# ── Delete Notification ───────────────────────
@notifications_bp.route('/<int:notif_id>/delete', methods=['POST'])
@login_required
def delete(notif_id):
    """Delete a notification."""
    notif = Notification.query.filter_by(id=notif_id, user_id=current_user.id).first_or_404()
    db.session.delete(notif)
    db.session.commit()
    return redirect(url_for('notifications.index'))
