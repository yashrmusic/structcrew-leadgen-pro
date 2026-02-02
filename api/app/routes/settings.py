"""
Settings Routes - API endpoints for app settings and configuration
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
import os

from app import db
from app.models import ApiKey

settings_bp = Blueprint('settings', __name__)


def verify_jwt_user():
    """Helper to verify JWT and return user ID as int"""
    user_id = get_jwt_identity()
    try:
        return int(user_id)
    except (ValueError, TypeError):
        return None


@settings_bp.route('/api-keys', methods=['GET'])
@jwt_required()
def get_api_keys():
    """Get all API keys (masked)"""
    if verify_jwt_user() is None:
        return jsonify({'error': 'Invalid user ID'}), 400
    
    keys = ApiKey.query.all()
    return jsonify({
        'api_keys': [key.to_dict() for key in keys]
    })


@settings_bp.route('/api-keys', methods=['POST'])
@jwt_required()
def add_api_key():
    """Add or update an API key"""
    if verify_jwt_user() is None:
        return jsonify({'error': 'Invalid user ID'}), 400
    
    data = request.get_json()
    
    key_name = data.get('name')
    key_value = data.get('value')
    
    if not key_name or not key_value:
        return jsonify({'error': 'Key name and value required'}), 400
    
    # Check if key exists
    existing = ApiKey.query.filter_by(key_name=key_name).first()
    
    if existing:
        existing.key_value = key_value
        message = 'API key updated'
    else:
        new_key = ApiKey(key_name=key_name, key_value=key_value)
        db.session.add(new_key)
        message = 'API key added'
    
    db.session.commit()
    
    return jsonify({'message': message})


@settings_bp.route('/api-keys/<key_name>', methods=['DELETE'])
@jwt_required()
def delete_api_key(key_name):
    """Delete an API key"""
    if verify_jwt_user() is None:
        return jsonify({'error': 'Invalid user ID'}), 400
    
    key = ApiKey.query.filter_by(key_name=key_name).first_or_404()
    
    db.session.delete(key)
    db.session.commit()
    
    return jsonify({'message': 'API key deleted'})


@settings_bp.route('/email-config', methods=['GET'])
@jwt_required()
def get_email_config():
    """Get email configuration"""
    if verify_jwt_user() is None:
        return jsonify({'error': 'Invalid user ID'}), 400
    
    return jsonify({
        'smtp_user': os.getenv('BREVO_SMTP_USER', ''),
        'from_email': os.getenv('FROM_EMAIL', ''),
        'from_name': os.getenv('FROM_NAME', ''),
        'subject': os.getenv('EMAIL_SUBJECT', ''),
        # Don't return password for security
        'smtp_pass_configured': bool(os.getenv('BREVO_SMTP_PASS'))
    })


@settings_bp.route('/email-config', methods=['PUT'])
@jwt_required()
def update_email_config():
    """Update email configuration"""
    if verify_jwt_user() is None:
        return jsonify({'error': 'Invalid user ID'}), 400
    
    data = request.get_json()
    
    # Update environment variables (in-memory only for now)
    # In production, these should be persisted securely
    if 'smtp_user' in data:
        os.environ['BREVO_SMTP_USER'] = data['smtp_user']
    
    if 'smtp_pass' in data:
        os.environ['BREVO_SMTP_PASS'] = data['smtp_pass']
    
    if 'from_email' in data:
        os.environ['FROM_EMAIL'] = data['from_email']
    
    if 'from_name' in data:
        os.environ['FROM_NAME'] = data['from_name']
    
    if 'subject' in data:
        os.environ['EMAIL_SUBJECT'] = data['subject']
    
    if 'template' in data:
        os.environ['EMAIL_TEMPLATE'] = data['template']
    
    return jsonify({'message': 'Email configuration updated'})


@settings_bp.route('/email-template', methods=['GET'])
@jwt_required()
def get_email_template():
    """Get email template"""
    if verify_jwt_user() is None:
        return jsonify({'error': 'Invalid user ID'}), 400
    
    template = os.getenv('EMAIL_TEMPLATE', '')
    
    if not template:
        # Return default template
        template = """Hello,

I came across {company_name} while researching architecture studios and would love to explore potential collaboration opportunities.

StructCrew specializes in helping architecture firms streamline their operations and connect with new clients. We'd be happy to discuss how we might support your growth.

Would you be available for a brief call this week?

Best regards,
StructCrew Team

---
To unsubscribe, reply with "unsubscribe"
"""
    
    return jsonify({'template': template})


@settings_bp.route('/email-template', methods=['PUT'])
@jwt_required()
def update_email_template():
    """Update email template"""
    if verify_jwt_user() is None:
        return jsonify({'error': 'Invalid user ID'}), 400
    
    data = request.get_json()
    template = data.get('template')
    
    if not template:
        return jsonify({'error': 'Template required'}), 400
    
    os.environ['EMAIL_TEMPLATE'] = template
    
    return jsonify({'message': 'Email template updated'})


@settings_bp.route('/system-status', methods=['GET'])
@jwt_required()
def get_system_status():
    """Get system status and configuration"""
    if verify_jwt_user() is None:
        return jsonify({'error': 'Invalid user ID'}), 400
    
    return jsonify({
        'groq_configured': bool(os.getenv('GROQ_API_KEY')),
        'brevo_configured': bool(os.getenv('BREVO_SMTP_USER') and os.getenv('BREVO_SMTP_PASS')),
        'resend_configured': bool(os.getenv('RESEND_API_KEY')),
        'database_url_configured': bool(os.getenv('DATABASE_URL'))
    })
