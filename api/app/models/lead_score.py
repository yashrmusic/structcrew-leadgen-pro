"""
Lead Scoring Model
Tracks lead quality and engagement scores
"""
from app import db
from datetime import datetime

class LeadScore(db.Model):
    __tablename__ = 'lead_scores'
    
    id = db.Column(db.Integer, primary_key=True)
    email_id = db.Column(db.Integer, db.ForeignKey('emails.id'), nullable=False, unique=True)
    campaign_id = db.Column(db.Integer, db.ForeignKey('campaigns.id'), nullable=False)
    
    # Score components (0-100 each)
    data_quality_score = db.Column(db.Integer, default=0)  # Complete info
    engagement_score = db.Column(db.Integer, default=0)    # Opens, clicks
    reply_score = db.Column(db.Integer, default=0)         # Replies received
    
    # Total score (calculated)
    total_score = db.Column(db.Integer, default=0)
    
    # Rating
    rating = db.Column(db.String(20), default='cold')  # cold, warm, hot
    
    # Notes
    notes = db.Column(db.Text, nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def calculate_total(self):
        """Calculate total score based on components"""
        self.total_score = (
            self.data_quality_score * 0.4 +
            self.engagement_score * 0.4 +
            self.reply_score * 0.2
        )
        
        # Update rating based on total score
        if self.total_score >= 70:
            self.rating = 'hot'
        elif self.total_score >= 40:
            self.rating = 'warm'
        else:
            self.rating = 'cold'
        
        return self.total_score
    
    def to_dict(self):
        return {
            'id': self.id,
            'email_id': self.email_id,
            'campaign_id': self.campaign_id,
            'data_quality_score': self.data_quality_score,
            'engagement_score': self.engagement_score,
            'reply_score': self.reply_score,
            'total_score': self.total_score,
            'rating': self.rating,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class LeadScoreHistory(db.Model):
    __tablename__ = 'lead_score_history'
    
    id = db.Column(db.Integer, primary_key=True)
    lead_score_id = db.Column(db.Integer, db.ForeignKey('lead_scores.id'), nullable=False)
    score_type = db.Column(db.String(50), nullable=False)  # data_quality, engagement, reply
    points = db.Column(db.Integer, nullable=False)
    reason = db.Column(db.String(255), nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'lead_score_id': self.lead_score_id,
            'score_type': self.score_type,
            'points': self.points,
            'reason': self.reason,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
