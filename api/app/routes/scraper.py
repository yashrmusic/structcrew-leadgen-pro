"""
Scraper Routes - API endpoints for Instagram scraping
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from threading import Thread

from app import db
from app.models import Campaign
from app.services import ScraperService

scraper_bp = Blueprint('scraper', __name__)


def run_scraper_async(campaign_id: int, username: str, max_posts: int):
    """Run scraper in background thread"""
    with db.app.app_context():
        service = ScraperService(campaign_id)
        service.scrape(username, max_posts)


@scraper_bp.route('/start/<int:campaign_id>', methods=['POST'])
@jwt_required()
def start_scrape(campaign_id):
    """Start scraping for a campaign"""
    campaign = Campaign.query.get_or_404(campaign_id)
    
    data = request.get_json() or {}
    username = data.get('username', campaign.target_username)
    max_posts = data.get('max_posts', campaign.max_posts)
    
    # Validate
    if campaign.status not in ['pending', 'failed']:
        return jsonify({
            'error': f'Cannot start scraping. Campaign status is {campaign.status}'
        }), 400
    
    # Start scraping in background thread
    thread = Thread(
        target=run_scraper_async,
        args=(campaign_id, username, max_posts)
    )
    thread.daemon = True
    thread.start()
    
    return jsonify({
        'message': 'Scraping started',
        'campaign_id': campaign_id,
        'username': username,
        'max_posts': max_posts,
        'status': 'scraping'
    })


@scraper_bp.route('/status/<int:campaign_id>', methods=['GET'])
@jwt_required()
def get_scrape_status(campaign_id):
    """Get scraping status for a campaign"""
    campaign = Campaign.query.get_or_404(campaign_id)
    
    return jsonify({
        'campaign_id': campaign_id,
        'status': campaign.status,
        'posts_scraped': campaign.posts_scraped,
        'message': getattr(campaign, 'status_message', None),
        'error': campaign.error_message
    })


@scraper_bp.route('/stop/<int:campaign_id>', methods=['POST'])
@jwt_required()
def stop_scrape(campaign_id):
    """Stop scraping for a campaign (soft stop)"""
    campaign = Campaign.query.get_or_404(campaign_id)
    
    if campaign.status != 'scraping':
        return jsonify({
            'error': f'Campaign is not currently scraping. Status: {campaign.status}'
        }), 400
    
    # Note: Actual stopping would require more complex thread management
    # For now, we just update the status
    campaign.status = 'pending'
    db.session.commit()
    
    return jsonify({
        'message': 'Scraping stop requested',
        'campaign_id': campaign_id
    })
