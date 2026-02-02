"""
OCR Routes - API endpoints for OCR processing
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from threading import Thread

from app import db
from app.models import Campaign
from app.services import OCRService

ocr_bp = Blueprint('ocr', __name__)


def run_ocr_async(campaign_id: int):
    """Run OCR in background thread"""
    with db.app.app_context():
        service = OCRService(campaign_id)
        service.process_campaign()


@ocr_bp.route('/start/<int:campaign_id>', methods=['POST'])
@jwt_required()
def start_ocr(campaign_id):
    """Start OCR processing for a campaign"""
    campaign = Campaign.query.get_or_404(campaign_id)
    
    # Validate
    if campaign.status not in ['pending_ocr', 'pending', 'scraping']:
        return jsonify({
            'error': f'Cannot start OCR. Campaign status is {campaign.status}'
        }), 400
    
    # Check if there are posts to process
    if campaign.posts_scraped == 0:
        return jsonify({
            'error': 'No posts to process. Please scrape first.'
        }), 400
    
    # Start OCR in background thread
    thread = Thread(target=run_ocr_async, args=(campaign_id,))
    thread.daemon = True
    thread.start()
    
    return jsonify({
        'message': 'OCR processing started',
        'campaign_id': campaign_id,
        'status': 'ocr'
    })


@ocr_bp.route('/status/<int:campaign_id>', methods=['GET'])
@jwt_required()
def get_ocr_status(campaign_id):
    """Get OCR status for a campaign"""
    campaign = Campaign.query.get_or_404(campaign_id)
    
    return jsonify({
        'campaign_id': campaign_id,
        'status': campaign.status,
        'posts_scraped': campaign.posts_scraped,
        'emails_found': campaign.emails_found,
        'message': getattr(campaign, 'status_message', None),
        'error': campaign.error_message
    })


@ocr_bp.route('/reprocess/<int:campaign_id>', methods=['POST'])
@jwt_required()
def reprocess_ocr(campaign_id):
    """Reprocess all images for a campaign"""
    campaign = Campaign.query.get_or_404(campaign_id)
    
    # Reset OCR status
    campaign.status = 'pending_ocr'
    campaign.emails_found = 0
    db.session.commit()
    
    # Start OCR in background thread
    thread = Thread(target=run_ocr_async, args=(campaign_id,))
    thread.daemon = True
    thread.start()
    
    return jsonify({
        'message': 'OCR reprocessing started',
        'campaign_id': campaign_id,
        'status': 'ocr'
    })
