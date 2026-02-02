"""
Blacklist/Whitelist Model
Manages email lists for compliance and targeting
"""
from app import db
from datetime import datetime

class EmailList(db.Model):
    __tablename__ = 'email_lists'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), nullable=False)
    list_type = db.Column(db.String(50), nullable=False)  # blacklist, whitelist, unsubscribe, bounce
    
    # Source info
    source = db.Column(db.String(100), nullable=True)  # manual, import, bounce, unsubscribe
    campaign_id = db.Column(db.Integer, db.ForeignKey('campaigns.id'), nullable=True)
    
    # Reason and notes
    reason = db.Column(db.String(255), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    
    # Active status
    is_active = db.Column(db.Boolean, default=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        db.UniqueConstraint('email', 'list_type', name='unique_email_list'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'email': self.email,
            'list_type': self.list_type,
            'source': self.source,
            'campaign_id': self.campaign_id,
            'reason': self.reason,
            'notes': self.notes,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class DomainList(db.Model):
    __tablename__ = 'domain_lists'
    
    id = db.Column(db.Integer, primary_key=True)
    domain = db.Column(db.String(255), nullable=False)
    list_type = db.Column(db.String(50), nullable=False)  # blacklist, whitelist
    
    source = db.Column(db.String(100), nullable=True)
    reason = db.Column(db.String(255), nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        db.UniqueConstraint('domain', 'list_type', name='unique_domain_list'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'domain': self.domain,
            'list_type': self.list_type,
            'source': self.source,
            'reason': self.reason,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
