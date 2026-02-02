from app import db
from datetime import datetime
from cryptography.fernet import Fernet
import os

# Initialize encryption key
ENCRYPTION_KEY = os.getenv('ENCRYPTION_KEY', Fernet.generate_key())
cipher_suite = Fernet(ENCRYPTION_KEY)

class ApiKey(db.Model):
    __tablename__ = 'api_keys'
    
    id = db.Column(db.Integer, primary_key=True)
    service = db.Column(db.String(100), nullable=False)  # groq, resend, brevo, gmail
    key_name = db.Column(db.String(100), nullable=True)
    encrypted_key = db.Column(db.Text, nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def set_key(self, api_key):
        """Encrypt and store API key"""
        self.encrypted_key = cipher_suite.encrypt(api_key.encode()).decode()
    
    def get_key(self):
        """Decrypt and return API key"""
        return cipher_suite.decrypt(self.encrypted_key.encode()).decode()
    
    def to_dict(self):
        return {
            'id': self.id,
            'service': self.service,
            'key_name': self.key_name,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
