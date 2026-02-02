from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models import LeadScore, LeadScoreHistory, Email, Campaign

lead_scores_bp = Blueprint('lead_scores', __name__)


@lead_scores_bp.route('', methods=['GET'])
@jwt_required()
def get_lead_scores():
    """List lead scores"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    rating = request.args.get('rating')
    campaign_id = request.args.get('campaign_id', type=int)
    min_score = request.args.get('min_score', type=int)
    
    query = LeadScore.query
    
    if rating:
        query = query.filter_by(rating=rating)
    if campaign_id:
        query = query.filter_by(campaign_id=campaign_id)
    if min_score is not None:
        query = query.filter(LeadScore.total_score >= min_score)
    
    scores = query.order_by(LeadScore.total_score.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'lead_scores': [s.to_dict() for s in scores.items],
        'total': scores.total,
        'pages': scores.pages,
        'current_page': page
    })


@lead_scores_bp.route('/<int:id>', methods=['GET'])
@jwt_required()
def get_lead_score(id):
    """Get lead score details"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    score = LeadScore.query.get_or_404(id)
    
    # Get history
    history = LeadScoreHistory.query.filter_by(lead_score_id=id).all()
    
    # Get email details
    email = Email.query.get(score.email_id)
    campaign = Campaign.query.get(score.campaign_id)
    
    return jsonify({
        'lead_score': score.to_dict(),
        'history': [h.to_dict() for h in history],
        'email': email.to_dict() if email else None,
        'campaign': campaign.to_dict() if campaign else None
    })


@lead_scores_bp.route('/<int:id>', methods=['PUT'])
@jwt_required()
def update_lead_score(id):
    """Update lead score"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    score = LeadScore.query.get_or_404(id)
    data = request.get_json()
    
    # Update score components
    if 'data_quality_score' in data:
        score.data_quality_score = data['data_quality_score']
    if 'engagement_score' in data:
        score.engagement_score = data['engagement_score']
    if 'reply_score' in data:
        score.reply_score = data['reply_score']
    if 'notes' in data:
        score.notes = data['notes']
    
    # Recalculate total score
    score.calculate_total()
    db.session.commit()
    
    return jsonify(score.to_dict())


@lead_scores_bp.route('/calculate/<int:campaign_id>', methods=['POST'])
@jwt_required()
def calculate_scores(campaign_id):
    """Calculate scores for campaign"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    campaign = Campaign.query.get(campaign_id)
    if not campaign:
        return jsonify({'error': 'Campaign not found'}), 404
    
    from app.services.lead_score_service import LeadScoreService
    service = LeadScoreService()
    result = service.calculate_campaign_scores(campaign_id)
    
    if result['success']:
        return jsonify({
            'message': result['message'],
            'calculated_count': result['calculated_count'],
            'campaign_id': campaign_id
        })
    else:
        return jsonify({'error': result.get('error', 'Failed to calculate scores')}), 400


@lead_scores_bp.route('/stats', methods=['GET'])
@jwt_required()
def get_lead_score_stats():
    """Get scoring statistics"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    # Count by rating
    hot_count = LeadScore.query.filter_by(rating='hot').count()
    warm_count = LeadScore.query.filter_by(rating='warm').count()
    cold_count = LeadScore.query.filter_by(rating='cold').count()
    total_count = LeadScore.query.count()
    
    # Average scores
    from sqlalchemy import func
    avg_data_quality = db.session.query(func.avg(LeadScore.data_quality_score)).scalar() or 0
    avg_engagement = db.session.query(func.avg(LeadScore.engagement_score)).scalar() or 0
    avg_reply = db.session.query(func.avg(LeadScore.reply_score)).scalar() or 0
    avg_total = db.session.query(func.avg(LeadScore.total_score)).scalar() or 0
    
    # Top performing campaigns
    campaign_stats = db.session.query(
        LeadScore.campaign_id,
        func.avg(LeadScore.total_score).label('avg_score'),
        func.count(LeadScore.id).label('lead_count')
    ).group_by(LeadScore.campaign_id).order_by(func.avg(LeadScore.total_score).desc()).limit(5).all()
    
    return jsonify({
        'stats': {
            'total_leads_scored': total_count,
            'hot_leads': hot_count,
            'warm_leads': warm_count,
            'cold_leads': cold_count,
            'hot_rate': (hot_count / total_count * 100) if total_count > 0 else 0,
            'average_scores': {
                'data_quality': round(avg_data_quality, 2),
                'engagement': round(avg_engagement, 2),
                'reply': round(avg_reply, 2),
                'total': round(avg_total, 2)
            },
            'top_campaigns': [
                {
                    'campaign_id': stat.campaign_id,
                    'campaign_name': Campaign.query.get(stat.campaign_id).name if Campaign.query.get(stat.campaign_id) else 'Unknown',
                    'avg_score': round(stat.avg_score, 2),
                    'lead_count': stat.lead_count
                } for stat in campaign_stats
            ]
        }
    })


@lead_scores_bp.route('/<int:id>/history', methods=['POST'])
@jwt_required()
def add_score_history(id):
    """Add score history entry"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    score = LeadScore.query.get_or_404(id)
    data = request.get_json()
    
    history = LeadScoreHistory(
        lead_score_id=id,
        score_type=data.get('score_type'),
        points=data.get('points', 0),
        reason=data.get('reason')
    )
    
    db.session.add(history)
    db.session.commit()
    
    return jsonify(history.to_dict()), 201
