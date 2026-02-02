"""
Email Service - Send emails using Brevo SMTP
"""
import os
import smtplib
import time
import random
import logging
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional, Callable, Dict, List

from app import db
from app.models import Campaign, Email

logger = logging.getLogger(__name__)


class EmailService:
    """Service for sending emails to extracted leads"""
    
    def __init__(self, campaign_id: int, progress_callback: Optional[Callable] = None):
        self.campaign_id = campaign_id
        self.campaign = Campaign.query.get(campaign_id)
        self.progress_callback = progress_callback
        
        # Get email configuration
        self.smtp_user = os.getenv('BREVO_SMTP_USER')
        self.smtp_pass = os.getenv('BREVO_SMTP_PASS')
        self.from_email = os.getenv('FROM_EMAIL', 'structcrew@gmail.com')
        self.from_name = os.getenv('FROM_NAME', 'StructCrew Team')
        
        # Email template
        self.subject = os.getenv('EMAIL_SUBJECT', 'Architecture Project Collaboration Opportunity')
        self.template = self._get_default_template()
    
    def update_progress(self, message: str, progress: int):
        """Update campaign progress"""
        if self.campaign:
            self.campaign.status_message = message
            db.session.commit()
        
        if self.progress_callback:
            self.progress_callback({'message': message, 'progress': progress})
        
        logger.info(f"[{self.campaign_id}] {message} ({progress}%)")
    
    def send_campaign_emails(self, email_ids: Optional[List[int]] = None) -> Dict:
        """
        Send emails for a campaign
        
        Args:
            email_ids: Optional list of specific email IDs to send
            
        Returns:
            Dict with sending results
        """
        if not self.campaign:
            return {'success': False, 'error': 'Campaign not found'}
        
        if not self.smtp_user or not self.smtp_pass:
            return {'success': False, 'error': 'Email credentials not configured'}
        
        # Update campaign status
        self.campaign.status = 'sending'
        db.session.commit()
        
        self.update_progress("Starting email sending...", 0)
        
        try:
            # Get pending emails
            query = Email.query.filter_by(campaign_id=self.campaign_id, status='pending')
            if email_ids:
                query = query.filter(Email.id.in_(email_ids))
            
            pending_emails = query.all()
            
            if not pending_emails:
                self.update_progress("No pending emails to send", 100)
                self.campaign.status = 'completed'
                self.campaign.completed_at = datetime.utcnow()
                db.session.commit()
                return {'success': True, 'sent': 0, 'failed': 0}
            
            total = len(pending_emails)
            sent_count = 0
            failed_count = 0
            
            for i, email_record in enumerate(pending_emails):
                # Generate tracking ID if not exists
                if not email_record.tracking_id:
                    from app.services.tracking_service import generate_tracking_id
                    email_record.tracking_id = generate_tracking_id()
                    db.session.commit()
                
                result = self._send_single_email(email_record)
                
                if result['success']:
                    sent_count += 1
                    email_record.status = 'sent'
                    email_record.sent_at = datetime.utcnow()
                else:
                    failed_count += 1
                    email_record.status = 'failed'
                    email_record.error_message = result.get('error', 'Unknown error')
                
                db.session.commit()
                
                # Update progress
                progress = int(((i + 1) / total) * 100)
                self.update_progress(f"Sent {i + 1}/{total} emails", progress)
                
                # Rate limiting - Brevo free tier allows 300 emails/day
                time.sleep(random.uniform(1, 2))
            
            # Update campaign
            self.campaign.emails_sent = sent_count
            self.campaign.status = 'completed'
            self.campaign.completed_at = datetime.utcnow()
            db.session.commit()
            
            self.update_progress(
                f"Sending complete: {sent_count} sent, {failed_count} failed", 
                100
            )
            
            return {
                'success': True,
                'sent': sent_count,
                'failed': failed_count,
                'total': total
            }
            
        except Exception as e:
            logger.error(f"Email sending error: {e}")
            self.campaign.status = 'failed'
            self.campaign.error_message = str(e)
            db.session.commit()
            return {'success': False, 'error': str(e)}
    
    def _send_single_email(self, email_record: Email) -> Dict:
        """Send a single email with tracking"""
        try:
            # Personalize email
            body = self._personalize_email(email_record)
            
            # Add tracking if tracking_id exists
            if email_record.tracking_id:
                from app.services.tracking_service import add_tracking_to_email
                # Use API base URL from environment or default
                base_url = os.getenv('API_BASE_URL', 'http://localhost:5000')
                body = add_tracking_to_email(body, email_record.tracking_id, base_url)
            
            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = self.subject
            msg['From'] = f"{self.from_name} <{self.from_email}>"
            msg['To'] = email_record.email
            msg['List-Unsubscribe'] = f"<mailto:{self.from_email}?subject=unsubscribe>"
            
            # Attach plain text body
            msg.attach(MIMEText(body, 'plain'))
            
            # Also create HTML version with tracking
            html_body = self._create_html_version(body, email_record)
            msg.attach(MIMEText(html_body, 'html'))
            
            # Connect and send
            server = smtplib.SMTP('smtp-relay.brevo.com', 587)
            server.starttls()
            server.login(self.smtp_user, self.smtp_pass)
            server.sendmail(self.from_email, [email_record.email], msg.as_string())
            server.quit()
            
            logger.info(f"Sent to {email_record.email}")
            return {'success': True}
            
        except Exception as e:
            logger.error(f"Failed to send to {email_record.email}: {e}")
            return {'success': False, 'error': str(e)}
    
    def _create_html_version(self, text_body: str, email_record: Email) -> str:
        """Create HTML version of email with tracking"""
        # Convert plain text to simple HTML
        html = text_body.replace('\n', '<br>')
        
        # Add tracking pixel if tracking_id exists
        if email_record.tracking_id:
            base_url = os.getenv('API_BASE_URL', 'http://localhost:5000')
            tracking_pixel = f'<img src="{base_url}/api/emails/track/open/{email_record.tracking_id}" width="1" height="1" alt="" />'
            html = f"<html><body>{html}{tracking_pixel}</body></html>"
        else:
            html = f"<html><body>{html}</body></html>"
        
        return html
    
    def _personalize_email(self, email_record: Email) -> str:
        """Personalize email template with recipient data"""
        body = self.template
        
        # Replace placeholders
        if email_record.company_name:
            body = body.replace('{company_name}', email_record.company_name)
        else:
            body = body.replace('{company_name}', 'your studio')
        
        if email_record.job_title:
            body = body.replace('{job_title}', email_record.job_title)
        else:
            body = body.replace('{job_title}', 'team')
        
        return body
    
    def _get_default_template(self) -> str:
        """Get default email template"""
        custom_template = os.getenv('EMAIL_TEMPLATE')
        if custom_template:
            return custom_template
        
        return """Hello,

I came across {company_name} while researching architecture studios and would love to explore potential collaboration opportunities.

StructCrew specializes in helping architecture firms streamline their operations and connect with new clients. We'd be happy to discuss how we might support your growth.

Would you be available for a brief call this week?

Best regards,
StructCrew Team

---
To unsubscribe, reply with "unsubscribe"
"""
    
    def test_connection(self) -> Dict:
        """Test SMTP connection"""
        try:
            server = smtplib.SMTP('smtp-relay.brevo.com', 587)
            server.starttls()
            server.login(self.smtp_user, self.smtp_pass)
            server.quit()
            return {'success': True, 'message': 'SMTP connection successful'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
