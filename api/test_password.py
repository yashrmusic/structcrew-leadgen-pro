from app import create_app, db
from app.models import User
import bcrypt

app = create_app()

with app.app_context():
    # Get admin user
    admin = User.query.filter_by(email='admin@structcrew.com').first()
    
    if admin:
        print('Admin User Found:')
        print(f'Email: {admin.email}')
        print(f'Name: {admin.name}')
        print(f'Role: {admin.role}')
        print(f'Password Hash: {admin.password_hash}')
        
        # Test password verification
        test_password = 'Admin@123'
        is_valid = admin.check_password(test_password)
        print(f'\nTesting password "{test_password}":')
        print(f'Valid: {is_valid}')
        
        # If invalid, reset the password
        if not is_valid:
            print('\nPassword verification failed. Resetting password...')
            admin.set_password(test_password)
            db.session.commit()
            print('Password reset successfully')
            
            # Verify again
            is_valid_after = admin.check_password(test_password)
            print(f'Password valid after reset: {is_valid_after}')
    else:
        print('Admin user not found')
