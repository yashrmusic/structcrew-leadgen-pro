from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models import Campaign, Post, Email
from app.services.automation_service import get_scheduler_status
from datetime import datetime

campaigns_bp = Blueprint('campaigns', __name__)

@campaigns_bp.route('', methods=['GET'])
@jwt_required()
def get_campaigns():
    """Get all campaigns"""
    # Get user ID from JWT and verify it
    user_id = get_jwt_identity()
    # Convert to int if it's a string (JWT stores as string)
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    
    campaigns = Campaign.query.order_by(Campaign.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'campaigns': [c.to_dict() for c in campaigns.items],
        'total': campaigns.total,
        'pages': campaigns.pages,
        'current_page': page
    })

@campaigns_bp.route('/<int:id>', methods=['GET'])
@jwt_required()
def get_campaign(id):
    """Get single campaign"""
    # Verify user ID from JWT
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    campaign = Campaign.query.get_or_404(id)
    return jsonify(campaign.to_dict())

@campaigns_bp.route('', methods=['POST'])
@jwt_required()
def create_campaign():
    """Create new campaign"""
    # Verify user ID from JWT
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    data = request.get_json()
    
    campaign = Campaign(
        name=data.get('name', f'Campaign {datetime.now().strftime("%Y-%m-%d %H:%M")}'),
        target_username=data.get('target_username', 'archijobs'),
        max_posts=data.get('max_posts', 500),
        status='pending'
    )
    
    db.session.add(campaign)
    db.session.commit()
    
    return jsonify(campaign.to_dict()), 201

@campaigns_bp.route('/<int:id>', methods=['DELETE'])
@jwt_required()
def delete_campaign(id):
    """Delete campaign"""
    campaign = Campaign.query.get_or_404(id)
    db.session.delete(campaign)
    db.session.commit()
    return jsonify({'message': 'Campaign deleted'}), 200

@campaigns_bp.route('/<int:id>/posts', methods=['GET'])
@jwt_required()
def get_campaign_posts(id):
    """Get posts for a campaign"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    posts = Post.query.filter_by(campaign_id=id).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'posts': [p.to_dict() for p in posts.items],
        'total': posts.total,
        'pages': posts.pages,
        'current_page': page
    })

@campaigns_bp.route('/<int:id>/emails', methods=['GET'])
@jwt_required()
def get_campaign_emails(id):
    """Get emails for a campaign"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    status = request.args.get('status')
    
    query = Email.query.filter_by(campaign_id=id)
    if status:
        query = query.filter_by(status=status)
    
    emails = query.paginate(page=page, per_page=per_page, error_out=False)
    
    return jsonify({
        'emails': [e.to_dict() for e in emails.items],
        'total': emails.total,
        'pages': emails.pages,
        'current_page': page
    })

@campaigns_bp.route('/<int:id>/stats', methods=['GET'])
@jwt_required()
def get_campaign_stats(id):
    """Get campaign statistics"""
    campaign = Campaign.query.get_or_404(id)
    
    total_emails = Email.query.filter_by(campaign_id=id).count()
    sent_emails = Email.query.filter_by(campaign_id=id, status='sent').count()
    pending_emails = Email.query.filter_by(campaign_id=id, status='pending').count()
    failed_emails = Email.query.filter_by(campaign_id=id, status='failed').count()
    
    return jsonify({
        'campaign': campaign.to_dict(),
        'stats': {
            'total_posts': campaign.posts_scraped,
            'total_emails': total_emails,
            'sent_emails': sent_emails,
            'pending_emails': pending_emails,
            'failed_emails': failed_emails,
            'send_rate': (sent_emails / total_emails * 100) if total_emails > 0 else 0
        }
    })


@campaigns_bp.route('/<int:id>/auto-run', methods=['POST'])
@jwt_required()
def schedule_auto_run(id):
    """Schedule a campaign for automatic execution"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    campaign = Campaign.query.get_or_404(id)
    data = request.get_json()
    
    # Parse scheduled_at datetime
    scheduled_at_str = data.get('scheduled_at')
    if not scheduled_at_str:
        return jsonify({'error': 'scheduled_at is required'}), 400
    
    try:
        # Handle ISO format datetime string
        scheduled_at = datetime.fromisoformat(scheduled_at_str.replace('Z', '+00:00'))
    except (ValueError, AttributeError):
        return jsonify({'error': 'Invalid scheduled_at format. Use ISO format (e.g., 2025-02-03T10:00:00)'}), 400
    
    # Ensure scheduled time is in the future
    if scheduled_at <= datetime.utcnow():
        return jsonify({'error': 'Scheduled time must be in the future'}), 400
    
    campaign.scheduled_at = scheduled_at
    campaign.auto_run = True
    campaign.status = 'scheduled'
    campaign.status_message = f'Scheduled to run at {scheduled_at.strftime("%Y-%m-%d %H:%M UTC")}'
    
    db.session.commit()
    
    return jsonify({
        'message': 'Campaign scheduled for auto-run',
        'campaign': campaign.to_dict()
    })


@campaigns_bp.route('/<int:id>/auto-run', methods=['DELETE'])
@jwt_required()
def cancel_auto_run(id):
    """Cancel scheduled auto-run for a campaign"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    campaign = Campaign.query.get_or_404(id)
    
    if not campaign.auto_run:
        return jsonify({'error': 'Campaign is not scheduled for auto-run'}), 400
    
    campaign.scheduled_at = None
    campaign.auto_run = False
    campaign.status = 'pending'
    campaign.status_message = 'Auto-run cancelled'
    
    db.session.commit()
    
    return jsonify({
        'message': 'Auto-run cancelled',
        'campaign': campaign.to_dict()
    })


@campaigns_bp.route('/scheduled', methods=['GET'])
@jwt_required()
def get_scheduled_campaigns():
    """Get all campaigns scheduled for auto-run"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    
    # Get campaigns that are scheduled and have auto_run enabled
    query = Campaign.query.filter(
        Campaign.auto_run == True,
        Campaign.scheduled_at != None
    ).order_by(Campaign.scheduled_at.asc())
    
    campaigns = query.paginate(page=page, per_page=per_page, error_out=False)
    
    return jsonify({
        'campaigns': [c.to_dict() for c in campaigns.items],
        'total': campaigns.total,
        'pages': campaigns.pages,
        'current_page': page
    })


@campaigns_bp.route('/run-all', methods=['POST'])
@jwt_required()
def run_all_campaigns():
    """Trigger all pending campaigns to run immediately"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    data = request.get_json() or {}
    campaign_ids = data.get('campaign_ids', [])
    
    if campaign_ids:
        # Run specific campaigns
        campaigns = Campaign.query.filter(
            Campaign.id.in_(campaign_ids),
            Campaign.status.in_(['pending', 'failed'])
        ).all()
    else:
        # Run all pending campaigns
        campaigns = Campaign.query.filter(
            Campaign.status.in_(['pending', 'failed'])
        ).all()
    
    started_count = 0
    for campaign in campaigns:
        campaign.status = 'scraping'
        campaign.status_message = 'Started via Run All'
        campaign.auto_run = False  # Clear any scheduled time
        campaign.scheduled_at = None
        started_count += 1
    
    db.session.commit()
    
    return jsonify({
        'message': f'Started {started_count} campaigns',
        'started_count': started_count,
        'campaigns': [c.to_dict() for c in campaigns]
    })


@campaigns_bp.route('/scheduler/status', methods=['GET'])
@jwt_required()
def get_scheduler_status_endpoint():
    """Get the status of the automation scheduler"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    status = get_scheduler_status()
    
    # Also get count of scheduled campaigns
    scheduled_count = Campaign.query.filter(
        Campaign.auto_run == True,
        Campaign.scheduled_at != None
    ).count()
    
    status['scheduled_campaigns_count'] = scheduled_count
    
    return jsonify(status)
