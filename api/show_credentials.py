from app import create_app, db
from app.models import User

app = create_app()

with app.app_context():
    users = User.query.all()
    print('='*50)
    print('ACCOUNTS IN DATABASE:')
    print('='*50)
    for u in users:
        print(f'\nID: {u.id}')
        print(f'Email: {u.email}')
        print(f'Name: {u.name}')
        print(f'Role: {u.role}')
        print(f'Active: {u.is_active}')
        print(f'Created: {u.created_at}')
    
    print('\n' + '='*50)
    print('LOGIN CREDENTIALS:')
    print('='*50)
    
    # Admin account
    admin = User.query.filter_by(role='admin').first()
    if admin:
        print('\n[ADMIN ACCOUNT - Full Access]')
        print(f'Email: {admin.email}')
        print(f'Password: Admin@123')
        print(f'Role: {admin.role}')
        print(f'Access: Full system access')
    
    # Regular user account
    user = User.query.filter_by(role='user').first()
    if user:
        print('\n[RESTRICTED USER ACCOUNT - Limited Access]')
        print(f'Email: {user.email}')
        print(f'Password: password123')
        print(f'Role: {user.role}')
        print(f'Access: Limited - view only')
    
    print('\n' + '='*50)
