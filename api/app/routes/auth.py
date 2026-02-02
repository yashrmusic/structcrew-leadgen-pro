"""
Authentication Routes - API endpoints for user auth
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
import bcrypt

from app import db
from app.models import User

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user"""
    data = request.get_json()
    
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({'error': 'Email and password required'}), 400
    
    # Check if user exists
    existing = User.query.filter_by(email=data['email']).first()
    if existing:
        return jsonify({'error': 'User already exists'}), 409
    
    # Hash password
    password_hash = bcrypt.hashpw(
        data['password'].encode('utf-8'),
        bcrypt.gensalt()
    ).decode('utf-8')
    
    # Create user
    user = User(
        email=data['email'],
        password_hash=password_hash,
        name=data.get('name', '')
    )
    
    db.session.add(user)
    db.session.commit()
    
    # Create token - convert user.id to string for JWT
    access_token = create_access_token(identity=str(user.id))
    
    return jsonify({
        'message': 'User created successfully',
        'token': access_token,
        'user': user.to_dict()
    }), 201


@auth_bp.route('/login', methods=['POST'])
def login():
    """Login user"""
    data = request.get_json()
    
    print(f"Login attempt - Email: {data.get('email') if data else 'No data'}")
    
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({'error': 'Email and password required'}), 400
    
    # Find user
    user = User.query.filter_by(email=data['email']).first()
    
    if not user:
        print(f"User not found: {data['email']}")
        return jsonify({'error': 'Invalid credentials'}), 401
    
    print(f"User found: {user.email}, Role: {user.role}")
    
    # Check password using User model method
    if not user.check_password(data['password']):
        print(f"Password check failed for user: {user.email}")
        return jsonify({'error': 'Invalid credentials'}), 401
    
    print(f"Password check successful for user: {user.email}")
    
    # Update last login
    from datetime import datetime
    user.last_login = datetime.utcnow()
    db.session.commit()
    
    # Create token - convert user.id to string for JWT
    access_token = create_access_token(identity=str(user.id))
    
    print(f"Token created for user: {user.email}")
    
    return jsonify({
        'token': access_token,
        'user': user.to_dict()
    })


@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def get_current_user():
    """Get current user info"""
    user_id = get_jwt_identity()
    # Convert string ID back to integer for database query
    user = User.query.get_or_404(int(user_id))
    
    return jsonify(user.to_dict())


@auth_bp.route('/me', methods=['PUT'])
@jwt_required()
def update_current_user():
    """Update current user info"""
    user_id = get_jwt_identity()
    user = User.query.get_or_404(int(user_id))
    
    data = request.get_json()
    
    if 'name' in data:
        user.name = data['name']
    
    if 'password' in data:
        user.password_hash = bcrypt.hashpw(
            data['password'].encode('utf-8'),
            bcrypt.gensalt()
        ).decode('utf-8')
    
    db.session.commit()
    
    return jsonify({
        'message': 'User updated',
        'user': user.to_dict()
    })
