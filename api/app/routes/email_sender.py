"""
Email Sender Routes - API endpoints for sending emails
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from threading import Thread

from app import db
from app.models import Campaign, Email
from app.services import EmailService

email_bp = Blueprint('email_sender', __name__)


def run_email_async(campaign_id: int, email_ids: list = None):
    """Run email sending in background thread"""
    with db.app.app_context():
        service = EmailService(campaign_id)
        service.send_campaign_emails(email_ids)


@email_bp.route('/send/<int:campaign_id>', methods=['POST'])
@jwt_required()
def send_emails(campaign_id):
    """Start sending emails for a campaign"""
    campaign = Campaign.query.get_or_404(campaign_id)
    data = request.get_json() or {}
    
    # Validate
    if campaign.status not in ['pending_sending', 'pending_ocr', 'completed']:
        return jsonify({
            'error': f'Cannot start sending. Campaign status is {campaign.status}'
        }), 400
    
    # Check if there are emails to send
    pending_count = Email.query.filter_by(
        campaign_id=campaign_id, 
        status='pending'
    ).count()
    
    if pending_count == 0:
        return jsonify({
            'error': 'No pending emails to send'
        }), 400
    
    # Get optional email IDs to send (for selective sending)
    email_ids = data.get('email_ids')
    
    # Start sending in background thread
    thread = Thread(
        target=run_email_async,
        args=(campaign_id, email_ids)
    )
    thread.daemon = True
    thread.start()
    
    return jsonify({
        'message': 'Email sending started',
        'campaign_id': campaign_id,
        'pending_emails': pending_count,
        'status': 'sending'
    })


@email_bp.route('/status/<int:campaign_id>', methods=['GET'])
@jwt_required()
def get_email_status(campaign_id):
    """Get email sending status for a campaign"""
    campaign = Campaign.query.get_or_404(campaign_id)
    
    # Get email counts
    total = Email.query.filter_by(campaign_id=campaign_id).count()
    sent = Email.query.filter_by(campaign_id=campaign_id, status='sent').count()
    pending = Email.query.filter_by(campaign_id=campaign_id, status='pending').count()
    failed = Email.query.filter_by(campaign_id=campaign_id, status='failed').count()
    
    return jsonify({
        'campaign_id': campaign_id,
        'status': campaign.status,
        'emails': {
            'total': total,
            'sent': sent,
            'pending': pending,
            'failed': failed
        },
        'message': getattr(campaign, 'status_message', None),
        'error': campaign.error_message
    })


@email_bp.route('/test', methods=['POST'])
@jwt_required()
def test_email_config():
    """Test email configuration"""
    service = EmailService(0)  # Campaign ID not needed for test
    result = service.test_connection()
    
    if result['success']:
        return jsonify(result)
    else:
        return jsonify(result), 400


@email_bp.route('/<int:email_id>/status', methods=['PUT'])
@jwt_required()
def update_email_status(email_id):
    """Update status of a specific email"""
    data = request.get_json()
    new_status = data.get('status')
    
    if new_status not in ['pending', 'sent', 'failed', 'bounced']:
        return jsonify({'error': 'Invalid status'}), 400
    
    email = Email.query.get_or_404(email_id)
    email.status = new_status
    
    if new_status == 'sent':
        from datetime import datetime
        email.sent_at = datetime.utcnow()
    
    db.session.commit()
    
    return jsonify({
        'message': 'Email status updated',
        'email_id': email_id,
        'status': new_status
    })


@email_bp.route('/<int:email_id>', methods=['DELETE'])
@jwt_required()
def delete_email(email_id):
    """Delete an email from the campaign"""
    email = Email.query.get_or_404(email_id)
    
    db.session.delete(email)
    db.session.commit()
    
    return jsonify({
        'message': 'Email deleted',
        'email_id': email_id
    })


# Tracking endpoints (no JWT required - accessed by email clients)
@email_bp.route('/track/open/<tracking_id>', methods=['GET'])
def track_open(tracking_id):
    """Track email open via tracking pixel"""
    from app.services.tracking_service import track_email_open
    
    track_email_open(tracking_id)
    
    # Return 1x1 transparent GIF
    from flask import Response
    gif_data = b'GIF89a\x01\x00\x01\x00\x80\x00\x00\xff\xff\xff\x00\x00\x00!\xf9\x04\x01\x00\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;'
    return Response(gif_data, mimetype='image/gif')


@email_bp.route('/track/click/<tracking_id>', methods=['GET'])
def track_click(tracking_id):
    """Track email link click and redirect"""
    from app.services.tracking_service import track_email_click
    from flask import redirect
    
    track_email_click(tracking_id)
    
    # Get redirect URL from query param or default
    redirect_url = request.args.get('url', 'https://structcrew.com')
    return redirect(redirect_url)


@email_bp.route('/tracking/stats/<int:campaign_id>', methods=['GET'])
@jwt_required()
def get_tracking_stats_endpoint(campaign_id):
    """Get email tracking statistics for a campaign"""
    from app.services.tracking_service import get_tracking_stats
    
    stats = get_tracking_stats(campaign_id)
    return jsonify(stats)


@email_bp.route('/tracking/stats', methods=['GET'])
@jwt_required()
def get_global_tracking_stats():
    """Get global email tracking statistics"""
    from app.services.tracking_service import get_tracking_stats
    
    stats = get_tracking_stats()
    return jsonify(stats)
