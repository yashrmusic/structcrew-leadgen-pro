from app import db
from datetime import datetime

class Email(db.Model):
    __tablename__ = 'emails'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey('posts.id'), nullable=True)
    campaign_id = db.Column(db.Integer, db.ForeignKey('campaigns.id'), nullable=False)
    company_name = db.Column(db.String(255), nullable=True)
    job_title = db.Column(db.String(255), nullable=True)
    status = db.Column(db.String(50), default='pending')  # pending, sent, failed, bounced, opened, clicked
    sent_at = db.Column(db.DateTime, nullable=True)
    opened = db.Column(db.Boolean, default=False)
    opened_at = db.Column(db.DateTime, nullable=True)
    clicked = db.Column(db.Boolean, default=False)
    clicked_at = db.Column(db.DateTime, nullable=True)
    click_count = db.Column(db.Integer, default=0)
    replied = db.Column(db.Boolean, default=False)
    tracking_id = db.Column(db.String(64), unique=True, nullable=True)
    error_message = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'email': self.email,
            'post_id': self.post_id,
            'campaign_id': self.campaign_id,
            'company_name': self.company_name,
            'job_title': self.job_title,
            'status': self.status,
            'sent_at': self.sent_at.isoformat() if self.sent_at else None,
            'opened': self.opened,
            'opened_at': self.opened_at.isoformat() if self.opened_at else None,
            'clicked': self.clicked,
            'clicked_at': self.clicked_at.isoformat() if self.clicked_at else None,
            'click_count': self.click_count,
            'replied': self.replied,
            'tracking_id': self.tracking_id,
            'error_message': self.error_message,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
