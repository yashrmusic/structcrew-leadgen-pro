from app import db
from datetime import datetime

class Campaign(db.Model):
    __tablename__ = 'campaigns'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(50), default='pending')  # pending, scraping, pending_ocr, ocr, pending_sending, sending, completed, failed
    target_username = db.Column(db.String(100), default='archijobs')
    max_posts = db.Column(db.Integer, default=500)
    posts_scraped = db.Column(db.Integer, default=0)
    emails_found = db.Column(db.Integer, default=0)
    emails_sent = db.Column(db.Integer, default=0)
    status_message = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    completed_at = db.Column(db.DateTime, nullable=True)
    error_message = db.Column(db.Text, nullable=True)
    scheduled_at = db.Column(db.DateTime, nullable=True)
    auto_run = db.Column(db.Boolean, default=False)
    
    # Relationships
    posts = db.relationship('Post', backref='campaign', lazy=True, cascade='all, delete-orphan')
    emails = db.relationship('Email', backref='campaign', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'status': self.status,
            'target_username': self.target_username,
            'max_posts': self.max_posts,
            'posts_scraped': self.posts_scraped,
            'emails_found': self.emails_found,
            'emails_sent': self.emails_sent,
            'status_message': self.status_message,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'scheduled_at': self.scheduled_at.isoformat() if self.scheduled_at else None,
            'auto_run': self.auto_run,
            'error_message': self.error_message,
            'progress': self.calculate_progress()
        }
    
    def calculate_progress(self):
        """Calculate overall campaign progress"""
        if self.status == 'completed':
            return 100
        elif self.status == 'pending':
            return 0
        elif self.status == 'scraping':
            return min(33, (self.posts_scraped / self.max_posts) * 33) if self.max_posts > 0 else 0
        elif self.status == 'ocr':
            return min(66, 33 + (self.emails_found / max(self.posts_scraped, 1)) * 33)
        elif self.status == 'sending':
            return min(100, 66 + (self.emails_sent / max(self.emails_found, 1)) * 34)
        return 0
