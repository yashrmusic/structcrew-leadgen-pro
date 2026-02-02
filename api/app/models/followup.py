"""
Follow-up Campaigns Model and Service
"""
from app import db
from datetime import datetime, timedelta

class FollowUpCampaign(db.Model):
    __tablename__ = 'followup_campaigns'
    
    id = db.Column(db.Integer, primary_key=True)
    parent_campaign_id = db.Column(db.Integer, db.ForeignKey('campaigns.id'), nullable=False)
    name = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(50), default='pending')  # pending, active, paused, completed
    
    # Follow-up settings
    delay_days = db.Column(db.Integer, default=3)  # Days after parent campaign to start
    trigger_status = db.Column(db.String(50), default='no_reply')  # no_reply, opened, clicked, all
    max_followups = db.Column(db.Integer, default=1)
    
    # Email template
    subject = db.Column(db.String(255), nullable=True)
    template = db.Column(db.Text, nullable=True)
    
    # Stats
    emails_sent = db.Column(db.Integer, default=0)
    emails_opened = db.Column(db.Integer, default=0)
    emails_clicked = db.Column(db.Integer, default=0)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    scheduled_at = db.Column(db.DateTime, nullable=True)
    started_at = db.Column(db.DateTime, nullable=True)
    completed_at = db.Column(db.DateTime, nullable=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'parent_campaign_id': self.parent_campaign_id,
            'name': self.name,
            'status': self.status,
            'delay_days': self.delay_days,
            'trigger_status': self.trigger_status,
            'max_followups': self.max_followups,
            'subject': self.subject,
            'template': self.template,
            'emails_sent': self.emails_sent,
            'emails_opened': self.emails_opened,
            'emails_clicked': self.emails_clicked,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'scheduled_at': self.scheduled_at.isoformat() if self.scheduled_at else None,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None
        }


class FollowUpEmail(db.Model):
    __tablename__ = 'followup_emails'
    
    id = db.Column(db.Integer, primary_key=True)
    followup_campaign_id = db.Column(db.Integer, db.ForeignKey('followup_campaigns.id'), nullable=False)
    original_email_id = db.Column(db.Integer, db.ForeignKey('emails.id'), nullable=False)
    email = db.Column(db.String(255), nullable=False)
    company_name = db.Column(db.String(255), nullable=True)
    
    status = db.Column(db.String(50), default='pending')  # pending, sent, opened, clicked, failed
    sent_at = db.Column(db.DateTime, nullable=True)
    opened_at = db.Column(db.DateTime, nullable=True)
    clicked_at = db.Column(db.DateTime, nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'followup_campaign_id': self.followup_campaign_id,
            'original_email_id': self.original_email_id,
            'email': self.email,
            'company_name': self.company_name,
            'status': self.status,
            'sent_at': self.sent_at.isoformat() if self.sent_at else None,
            'opened_at': self.opened_at.isoformat() if self.opened_at else None,
            'clicked_at': self.clicked_at.isoformat() if self.clicked_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
