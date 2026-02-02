"""
Follow-up Service - Manage follow-up campaigns
"""
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from app import db
from app.models import FollowUpCampaign, FollowUpEmail, Email, Campaign
from app.services.email_service import EmailService

logger = logging.getLogger(__name__)


class FollowUpService:
    """Service for managing follow-up email campaigns"""
    
    def __init__(self, followup_campaign_id: int):
        self.followup_campaign_id = followup_campaign_id
        self.campaign = FollowUpCampaign.query.get(followup_campaign_id)
    
    def start_campaign(self) -> Dict:
        """Start the follow-up campaign and queue emails"""
        if not self.campaign:
            return {'success': False, 'error': 'Follow-up campaign not found'}
        
        try:
            # Get target emails based on trigger status
            target_emails = self._get_target_emails()
            
            if not target_emails:
                logger.info(f"No target emails found for follow-up campaign {self.followup_campaign_id}")
                return {'success': False, 'error': 'No target emails found'}
            
            # Create follow-up email records
            created_count = 0
            for email in target_emails:
                # Check if already exists
                existing = FollowUpEmail.query.filter_by(
                    followup_campaign_id=self.followup_campaign_id,
                    original_email_id=email.id
                ).first()
                
                if not existing:
                    followup_email = FollowUpEmail(
                        followup_campaign_id=self.followup_campaign_id,
                        original_email_id=email.id,
                        email=email.email,
                        company_name=email.company_name,
                        status='pending'
                    )
                    db.session.add(followup_email)
                    created_count += 1
            
            # Update campaign status
            self.campaign.status = 'active'
            self.campaign.started_at = datetime.utcnow()
            db.session.commit()
            
            logger.info(f"Started follow-up campaign {self.followup_campaign_id} with {created_count} emails")
            
            return {
                'success': True,
                'message': f'Campaign started with {created_count} emails',
                'created_count': created_count
            }
            
        except Exception as e:
            logger.error(f"Error starting follow-up campaign: {e}")
            return {'success': False, 'error': str(e)}
    
    def _get_target_emails(self) -> List[Email]:
        """Get emails that match the trigger criteria"""
        parent_campaign_id = self.campaign.parent_campaign_id
        trigger_status = self.campaign.trigger_status
        
        query = Email.query.filter_by(campaign_id=parent_campaign_id)
        
        if trigger_status == 'no_reply':
            # Emails that were sent but not replied
            query = query.filter(
                Email.status.in_(['sent', 'opened', 'clicked']),
                Email.replied == False
            )
        elif trigger_status == 'opened':
            # Emails that were opened
            query = query.filter(Email.opened == True)
        elif trigger_status == 'clicked':
            # Emails that were clicked
            query = query.filter(Email.clicked == True)
        elif trigger_status == 'all':
            # All emails from parent campaign
            pass
        
        return query.all()
    
    def send_pending_emails(self) -> Dict:
        """Send pending follow-up emails"""
        if not self.campaign or self.campaign.status != 'active':
            return {'success': False, 'error': 'Campaign is not active'}
        
        try:
            # Get pending follow-up emails
            pending = FollowUpEmail.query.filter_by(
                followup_campaign_id=self.followup_campaign_id,
                status='pending'
            ).all()
            
            if not pending:
                return {'success': True, 'sent': 0, 'message': 'No pending emails'}
            
            # Use parent campaign's email service but customize subject/body
            email_service = EmailService(self.campaign.parent_campaign_id)
            
            # Override with follow-up template if set
            if self.campaign.subject:
                email_service.subject = self.campaign.subject
            if self.campaign.template:
                email_service.template = self.campaign.template
            
            sent_count = 0
            failed_count = 0
            
            for followup_email in pending:
                # Get original email for context
                original_email = Email.query.get(followup_email.original_email_id)
                if not original_email:
                    continue
                
                # Send follow-up
                result = email_service._send_single_email(original_email)
                
                if result['success']:
                    followup_email.status = 'sent'
                    followup_email.sent_at = datetime.utcnow()
                    sent_count += 1
                else:
                    followup_email.status = 'failed'
                    failed_count += 1
                
                db.session.commit()
            
            # Update campaign stats
            self.campaign.emails_sent += sent_count
            db.session.commit()
            
            logger.info(f"Sent {sent_count} follow-up emails for campaign {self.followup_campaign_id}")
            
            return {
                'success': True,
                'sent': sent_count,
                'failed': failed_count
            }
            
        except Exception as e:
            logger.error(f"Error sending follow-up emails: {e}")
            return {'success': False, 'error': str(e)}
    
    def complete_campaign(self) -> Dict:
        """Mark campaign as completed"""
        if not self.campaign:
            return {'success': False, 'error': 'Campaign not found'}
        
        self.campaign.status = 'completed'
        self.campaign.completed_at = datetime.utcnow()
        db.session.commit()
        
        return {'success': True, 'message': 'Campaign completed'}
    
    def get_stats(self) -> Dict:
        """Get campaign statistics"""
        if not self.campaign:
            return {'success': False, 'error': 'Campaign not found'}
        
        total = FollowUpEmail.query.filter_by(followup_campaign_id=self.followup_campaign_id).count()
        sent = FollowUpEmail.query.filter_by(followup_campaign_id=self.followup_campaign_id, status='sent').count()
        opened = FollowUpEmail.query.filter_by(followup_campaign_id=self.followup_campaign_id, status='opened').count()
        clicked = FollowUpEmail.query.filter_by(followup_campaign_id=self.followup_campaign_id, status='clicked').count()
        failed = FollowUpEmail.query.filter_by(followup_campaign_id=self.followup_campaign_id, status='failed').count()
        
        return {
            'success': True,
            'total': total,
            'sent': sent,
            'opened': opened,
            'clicked': clicked,
            'failed': failed,
            'open_rate': (opened / sent * 100) if sent > 0 else 0,
            'click_rate': (clicked / sent * 100) if sent > 0 else 0
        }


def process_due_followups():
    """Process all follow-up campaigns that are due to run"""
    due_campaigns = FollowUpCampaign.query.filter(
        FollowUpCampaign.status == 'active',
        FollowUpCampaign.scheduled_at <= datetime.utcnow()
    ).all()
    
    results = []
    for campaign in due_campaigns:
        service = FollowUpService(campaign.id)
        result = service.send_pending_emails()
        results.append({
            'campaign_id': campaign.id,
            'result': result
        })
    
    return results
