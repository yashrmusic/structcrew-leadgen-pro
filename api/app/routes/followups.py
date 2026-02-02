from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models import FollowUpCampaign, FollowUpEmail, Campaign, Email
from datetime import datetime

followups_bp = Blueprint('followups', __name__)


@followups_bp.route('', methods=['POST'])
@jwt_required()
def create_followup():
    """Create follow-up campaign"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    data = request.get_json()
    
    parent_campaign_id = data.get('parent_campaign_id')
    if not parent_campaign_id:
        return jsonify({'error': 'parent_campaign_id is required'}), 400
    
    campaign = Campaign.query.get(parent_campaign_id)
    if not campaign:
        return jsonify({'error': 'Parent campaign not found'}), 404
    
    followup = FollowUpCampaign(
        parent_campaign_id=parent_campaign_id,
        name=data.get('name', f'Follow-up {datetime.now().strftime("%Y-%m-%d %H:%M")}'),
        status='pending',
        delay_days=data.get('delay_days', 3),
        trigger_status=data.get('trigger_status', 'no_reply'),
        max_followups=data.get('max_followups', 1),
        subject=data.get('subject'),
        template=data.get('template')
    )
    
    db.session.add(followup)
    db.session.commit()
    
    return jsonify(followup.to_dict()), 201


@followups_bp.route('', methods=['GET'])
@jwt_required()
def get_followups():
    """List follow-up campaigns"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    status = request.args.get('status')
    
    query = FollowUpCampaign.query
    if status:
        query = query.filter_by(status=status)
    
    followups = query.order_by(FollowUpCampaign.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'followups': [f.to_dict() for f in followups.items],
        'total': followups.total,
        'pages': followups.pages,
        'current_page': page
    })


@followups_bp.route('/<int:id>', methods=['GET'])
@jwt_required()
def get_followup(id):
    """Get follow-up campaign details"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    followup = FollowUpCampaign.query.get_or_404(id)
    return jsonify(followup.to_dict())


@followups_bp.route('/<int:id>/start', methods=['POST'])
@jwt_required()
def start_followup(id):
    """Start follow-up campaign"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    followup = FollowUpCampaign.query.get_or_404(id)
    
    if followup.status == 'active':
        return jsonify({'error': 'Campaign is already active'}), 400
    
    from app.services.followup_service import FollowUpService
    service = FollowUpService(followup.id)
    result = service.start_campaign()
    
    if result['success']:
        return jsonify({
            'message': 'Follow-up campaign started',
            'followup': followup.to_dict()
        })
    else:
        return jsonify({'error': result.get('error', 'Failed to start campaign')}), 400


@followups_bp.route('/<int:id>/pause', methods=['POST'])
@jwt_required()
def pause_followup(id):
    """Pause follow-up"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    followup = FollowUpCampaign.query.get_or_404(id)
    
    if followup.status != 'active':
        return jsonify({'error': 'Campaign is not active'}), 400
    
    followup.status = 'paused'
    db.session.commit()
    
    return jsonify({
        'message': 'Follow-up campaign paused',
        'followup': followup.to_dict()
    })


@followups_bp.route('/<int:id>', methods=['DELETE'])
@jwt_required()
def delete_followup(id):
    """Delete follow-up"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    followup = FollowUpCampaign.query.get_or_404(id)
    db.session.delete(followup)
    db.session.commit()
    
    return jsonify({'message': 'Follow-up campaign deleted'}), 200


@followups_bp.route('/<int:id>/emails', methods=['GET'])
@jwt_required()
def get_followup_emails(id):
    """Get follow-up emails"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    followup = FollowUpCampaign.query.get_or_404(id)
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    status = request.args.get('status')
    
    query = FollowUpEmail.query.filter_by(followup_campaign_id=id)
    if status:
        query = query.filter_by(status=status)
    
    emails = query.paginate(page=page, per_page=per_page, error_out=False)
    
    return jsonify({
        'followup': followup.to_dict(),
        'emails': [e.to_dict() for e in emails.items],
        'total': emails.total,
        'pages': emails.pages,
        'current_page': page
    })


@followups_bp.route('/<int:id>/stats', methods=['GET'])
@jwt_required()
def get_followup_stats(id):
    """Get follow-up campaign statistics"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    followup = FollowUpCampaign.query.get_or_404(id)
    
    total_emails = FollowUpEmail.query.filter_by(followup_campaign_id=id).count()
    sent_emails = FollowUpEmail.query.filter_by(followup_campaign_id=id, status='sent').count()
    opened_emails = FollowUpEmail.query.filter_by(followup_campaign_id=id, status='opened').count()
    clicked_emails = FollowUpEmail.query.filter_by(followup_campaign_id=id, status='clicked').count()
    failed_emails = FollowUpEmail.query.filter_by(followup_campaign_id=id, status='failed').count()
    
    return jsonify({
        'followup': followup.to_dict(),
        'stats': {
            'total_emails': total_emails,
            'sent_emails': sent_emails,
            'opened_emails': opened_emails,
            'clicked_emails': clicked_emails,
            'failed_emails': failed_emails,
            'open_rate': (opened_emails / sent_emails * 100) if sent_emails > 0 else 0,
            'click_rate': (clicked_emails / sent_emails * 100) if sent_emails > 0 else 0
        }
    })
