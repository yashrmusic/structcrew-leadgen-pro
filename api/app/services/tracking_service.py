"""
Email Tracking Service - Pixel and link tracking
"""
import uuid
import logging
from datetime import datetime
from app import db
from app.models import Email

logger = logging.getLogger(__name__)


def generate_tracking_id():
    """Generate unique tracking ID for email"""
    return str(uuid.uuid4()).replace('-', '')


def add_tracking_to_email(email_body: str, tracking_id: str, base_url: str) -> str:
    """
    Add tracking pixel and convert links for tracking
    
    Args:
        email_body: HTML email content
        tracking_id: Unique tracking ID
        base_url: Base URL for tracking endpoints
        
    Returns:
        Modified HTML with tracking
    """
    # Add tracking pixel (1x1 transparent GIF)
    tracking_pixel = f'<img src="{base_url}/api/track/open/{tracking_id}" width="1" height="1" alt="" />'
    
    # Add pixel before closing body tag or at the end
    if '</body>' in email_body:
        email_body = email_body.replace('</body>', f'{tracking_pixel}</body>')
    else:
        email_body = f'{email_body}{tracking_pixel}'
    
    return email_body


def track_email_open(tracking_id: str) -> bool:
    """Record email open event"""
    try:
        email = Email.query.filter_by(tracking_id=tracking_id).first()
        if email and not email.opened:
            email.opened = True
            email.opened_at = datetime.utcnow()
            if email.status == 'sent':
                email.status = 'opened'
            db.session.commit()
            logger.info(f"Email {email.id} opened")
            return True
        return False
    except Exception as e:
        logger.error(f"Error tracking email open: {e}")
        return False


def track_email_click(tracking_id: str) -> bool:
    """Record email click event"""
    try:
        email = Email.query.filter_by(tracking_id=tracking_id).first()
        if email:
            email.clicked = True
            email.click_count += 1
            email.clicked_at = datetime.utcnow()
            if email.status in ['sent', 'opened']:
                email.status = 'clicked'
            db.session.commit()
            logger.info(f"Email {email.id} clicked (count: {email.click_count})")
            return True
        return False
    except Exception as e:
        logger.error(f"Error tracking email click: {e}")
        return False


def get_tracking_stats(campaign_id: int = None) -> dict:
    """Get email tracking statistics"""
    from sqlalchemy import func
    
    query = Email.query
    if campaign_id:
        query = query.filter_by(campaign_id=campaign_id)
    
    total = query.count()
    sent = query.filter(Email.status.in_(['sent', 'opened', 'clicked'])).count()
    opened = query.filter(Email.opened == True).count()
    clicked = query.filter(Email.clicked == True).count()
    
    return {
        'total': total,
        'sent': sent,
        'opened': opened,
        'clicked': clicked,
        'open_rate': (opened / sent * 100) if sent > 0 else 0,
        'click_rate': (clicked / sent * 100) if sent > 0 else 0,
        'ctor': (clicked / opened * 100) if opened > 0 else 0  # Click-to-open rate
    }
