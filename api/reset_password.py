from app import create_app, db
from app.models import User
import bcrypt

app = create_app()

with app.app_context():
    # Get the test user
    user = User.query.filter_by(email='test@example.com').first()
    
    if user:
        # Set a known password
        new_password = 'password123'
        password_hash = bcrypt.hashpw(
            new_password.encode('utf-8'),
            bcrypt.gensalt()
        ).decode('utf-8')
        
        user.password_hash = password_hash
        db.session.commit()
        
        print(f'Password updated for user: {user.email}')
        print(f'Email: {user.email}')
        print(f'Password: {new_password}')
    else:
        print('User not found')
