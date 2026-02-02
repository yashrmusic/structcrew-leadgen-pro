from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models import EmailList, DomainList
import csv
import io

email_lists_bp = Blueprint('email_lists', __name__)


@email_lists_bp.route('', methods=['GET'])
@jwt_required()
def get_email_lists():
    """List all email entries"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    list_type = request.args.get('list_type')
    is_active = request.args.get('is_active', type=lambda x: x.lower() == 'true')
    
    query = EmailList.query
    
    if list_type:
        query = query.filter_by(list_type=list_type)
    if is_active is not None:
        query = query.filter_by(is_active=is_active)
    
    entries = query.order_by(EmailList.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'entries': [e.to_dict() for e in entries.items],
        'total': entries.total,
        'pages': entries.pages,
        'current_page': page
    })


@email_lists_bp.route('', methods=['POST'])
@jwt_required()
def add_email_to_list():
    """Add email to list"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    data = request.get_json()
    
    email = data.get('email')
    list_type = data.get('list_type')
    
    if not email or not list_type:
        return jsonify({'error': 'email and list_type are required'}), 400
    
    if list_type not in ['blacklist', 'whitelist', 'unsubscribe', 'bounce']:
        return jsonify({'error': 'Invalid list_type. Must be one of: blacklist, whitelist, unsubscribe, bounce'}), 400
    
    # Check if already exists
    existing = EmailList.query.filter_by(email=email, list_type=list_type).first()
    if existing:
        return jsonify({'error': f'Email already exists in {list_type}'}), 400
    
    entry = EmailList(
        email=email,
        list_type=list_type,
        source=data.get('source', 'manual'),
        campaign_id=data.get('campaign_id'),
        reason=data.get('reason'),
        notes=data.get('notes'),
        is_active=data.get('is_active', True)
    )
    
    db.session.add(entry)
    db.session.commit()
    
    return jsonify(entry.to_dict()), 201


@email_lists_bp.route('/<int:id>', methods=['DELETE'])
@jwt_required()
def remove_from_list(id):
    """Remove from list"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    entry = EmailList.query.get_or_404(id)
    db.session.delete(entry)
    db.session.commit()
    
    return jsonify({'message': 'Email removed from list'}), 200


@email_lists_bp.route('/check/<email>', methods=['GET'])
@jwt_required()
def check_email(email):
    """Check if email is listed"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    # Check all list types for this email
    entries = EmailList.query.filter_by(email=email, is_active=True).all()
    
    if not entries:
        return jsonify({
            'email': email,
            'is_listed': False,
            'lists': []
        })
    
    return jsonify({
        'email': email,
        'is_listed': True,
        'lists': [e.list_type for e in entries],
        'entries': [e.to_dict() for e in entries]
    })


@email_lists_bp.route('/bulk-import', methods=['POST'])
@jwt_required()
def bulk_import():
    """Bulk import from CSV"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    list_type = request.form.get('list_type', 'blacklist')
    
    if list_type not in ['blacklist', 'whitelist', 'unsubscribe', 'bounce']:
        return jsonify({'error': 'Invalid list_type'}), 400
    
    try:
        stream = io.StringIO(file.stream.read().decode("UTF8"), newline=None)
        csv_reader = csv.DictReader(stream)
        
        imported_count = 0
        skipped_count = 0
        errors = []
        
        for row in csv_reader:
            email = row.get('email') or row.get('Email') or row.get('EMAIL')
            if not email:
                continue
            
            # Normalize email
            email = email.strip().lower()
            
            # Check if already exists
            existing = EmailList.query.filter_by(email=email, list_type=list_type).first()
            if existing:
                skipped_count += 1
                continue
            
            try:
                entry = EmailList(
                    email=email,
                    list_type=list_type,
                    source='import',
                    reason=row.get('reason') or row.get('Reason'),
                    notes=row.get('notes') or row.get('Notes'),
                    is_active=True
                )
                db.session.add(entry)
                imported_count += 1
            except Exception as e:
                errors.append(f'Error importing {email}: {str(e)}')
        
        db.session.commit()
        
        return jsonify({
            'message': f'Import complete: {imported_count} imported, {skipped_count} skipped',
            'imported_count': imported_count,
            'skipped_count': skipped_count,
            'errors': errors[:10] if errors else []  # Limit to first 10 errors
        })
        
    except Exception as e:
        return jsonify({'error': f'Import failed: {str(e)}'}), 400


@email_lists_bp.route('/<int:id>', methods=['PUT'])
@jwt_required()
def update_email_list_entry(id):
    """Update email list entry"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    entry = EmailList.query.get_or_404(id)
    data = request.get_json()
    
    if 'is_active' in data:
        entry.is_active = data['is_active']
    if 'reason' in data:
        entry.reason = data['reason']
    if 'notes' in data:
        entry.notes = data['notes']
    
    db.session.commit()
    
    return jsonify(entry.to_dict())


@email_lists_bp.route('/domains', methods=['GET'])
@jwt_required()
def get_domain_lists():
    """List domain entries"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    list_type = request.args.get('list_type')
    
    query = DomainList.query
    if list_type:
        query = query.filter_by(list_type=list_type)
    
    domains = query.order_by(DomainList.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'domains': [d.to_dict() for d in domains.items],
        'total': domains.total,
        'pages': domains.pages,
        'current_page': page
    })


@email_lists_bp.route('/domains', methods=['POST'])
@jwt_required()
def add_domain_to_list():
    """Add domain to list"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    data = request.get_json()
    
    domain = data.get('domain')
    list_type = data.get('list_type')
    
    if not domain or not list_type:
        return jsonify({'error': 'domain and list_type are required'}), 400
    
    # Normalize domain
    domain = domain.strip().lower()
    
    # Check if already exists
    existing = DomainList.query.filter_by(domain=domain, list_type=list_type).first()
    if existing:
        return jsonify({'error': f'Domain already exists in {list_type}'}), 400
    
    entry = DomainList(
        domain=domain,
        list_type=list_type,
        source=data.get('source', 'manual'),
        reason=data.get('reason'),
        is_active=data.get('is_active', True)
    )
    
    db.session.add(entry)
    db.session.commit()
    
    return jsonify(entry.to_dict()), 201
