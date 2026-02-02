from app import db
from datetime import datetime

class Post(db.Model):
    __tablename__ = 'posts'
    
    id = db.Column(db.Integer, primary_key=True)
    campaign_id = db.Column(db.Integer, db.ForeignKey('campaigns.id'), nullable=False)
    post_id = db.Column(db.String(255), unique=True, nullable=False)
    shortcode = db.Column(db.String(255), nullable=True)
    caption = db.Column(db.Text, nullable=True)
    image_url = db.Column(db.Text, nullable=True)
    image_path = db.Column(db.Text, nullable=True)
    ocr_text = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    emails = db.relationship('Email', backref='post', lazy=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'campaign_id': self.campaign_id,
            'post_id': self.post_id,
            'shortcode': self.shortcode,
            'caption': self.caption,
            'image_url': self.image_url,
            'image_path': self.image_path,
            'ocr_text': self.ocr_text,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'emails': [email.to_dict() for email in self.emails]
        }
