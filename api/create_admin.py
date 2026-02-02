from app import create_app, db
from app.models import User
import bcrypt

app = create_app()

with app.app_context():
    # Create admin account with full access
    admin_email = 'admin@structcrew.com'
    admin_password = 'Admin@123'
    admin_name = 'Admin User'
    
    # Check if admin already exists
    existing_admin = User.query.filter_by(email=admin_email).first()
    if existing_admin:
        print(f'Admin account already exists: {admin_email}')
        print(f'Updating password...')
        existing_admin.set_password(admin_password)
        existing_admin.role = 'admin'
        existing_admin.name = admin_name
        db.session.commit()
        print('Admin account updated successfully')
    else:
        # Create new admin
        admin = User(
            email=admin_email,
            name=admin_name,
            role='admin',
            is_active=True
        )
        admin.set_password(admin_password)
        db.session.add(admin)
        db.session.commit()
        print('Admin account created successfully')
    
    # Update existing test user to have limited access
    test_user = User.query.filter_by(email='test@example.com').first()
    if test_user:
        test_user.role = 'user'  # Limited access
        db.session.commit()
        print('Test user updated to limited access role')
    
    print('\n' + '='*50)
    print('ACCOUNTS CREATED/UPDATED:')
    print('='*50)
    print('\n🔴 ADMIN ACCOUNT (Full Access):')
    print(f'   Email: {admin_email}')
    print(f'   Password: {admin_password}')
    print(f'   Role: admin')
    print(f'   Access: Full system access')
    
    print('\n🟢 RESTRICTED USER ACCOUNT (Limited Access):')
    print(f'   Email: test@example.com')
    print(f'   Password: password123')
    print(f'   Role: user')
    print(f'   Access: Limited - view only')
    print('='*50)
