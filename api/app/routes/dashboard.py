from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models import Campaign, Post, Email
from sqlalchemy import func

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/stats', methods=['GET'])
@jwt_required()
def get_dashboard_stats():
    """Get dashboard statistics"""
    # Verify user ID from JWT
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    # Campaign stats
    total_campaigns = Campaign.query.count()
    active_campaigns = Campaign.query.filter(Campaign.status.in_(['scraping', 'ocr', 'sending'])).count()
    completed_campaigns = Campaign.query.filter_by(status='completed').count()
    
    # Post stats
    total_posts = Post.query.count()
    posts_with_ocr = Post.query.filter(Post.ocr_text.isnot(None)).count()
    
    # Email stats
    total_emails = Email.query.count()
    sent_emails = Email.query.filter_by(status='sent').count()
    pending_emails = Email.query.filter_by(status='pending').count()
    failed_emails = Email.query.filter_by(status='failed').count()
    
    # Recent campaigns
    recent_campaigns = Campaign.query.order_by(Campaign.created_at.desc()).limit(5).all()
    
    # Email provider stats (if we tracked this)
    # For now, just return overall stats
    
    return jsonify({
        'overview': {
            'total_campaigns': total_campaigns,
            'active_campaigns': active_campaigns,
            'completed_campaigns': completed_campaigns,
            'total_posts': total_posts,
            'posts_with_ocr': posts_with_ocr,
            'total_emails': total_emails,
            'sent_emails': sent_emails,
            'pending_emails': pending_emails,
            'failed_emails': failed_emails,
            'send_rate': (sent_emails / total_emails * 100) if total_emails > 0 else 0
        },
        'recent_campaigns': [c.to_dict() for c in recent_campaigns],
        'charts': {
            'emails_by_status': {
                'sent': sent_emails,
                'pending': pending_emails,
                'failed': failed_emails
            }
        }
    })

@dashboard_bp.route('/activity', methods=['GET'])
@jwt_required()
def get_recent_activity():
    """Get recent activity log"""
    # Get recent emails sent
    recent_emails = Email.query.filter_by(status='sent').order_by(Email.sent_at.desc()).limit(10).all()
    
    # Get recent campaigns
    recent_campaigns = Campaign.query.order_by(Campaign.updated_at.desc()).limit(5).all()
    
    activity = []
    
    for email in recent_emails:
        activity.append({
            'type': 'email_sent',
            'message': f"Email sent to {email.email}",
            'timestamp': email.sent_at.isoformat() if email.sent_at else None
        })
    
    for campaign in recent_campaigns:
        activity.append({
            'type': 'campaign_update',
            'message': f"Campaign '{campaign.name}' - {campaign.status}",
            'timestamp': campaign.updated_at.isoformat() if campaign.updated_at else None
        })
    
    # Sort by timestamp
    activity.sort(key=lambda x: x['timestamp'] or '', reverse=True)
    
    return jsonify({'activity': activity[:20]})
