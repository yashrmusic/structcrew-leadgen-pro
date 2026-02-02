from app import create_app, db
import sqlite3

app = create_app()

# Get database path from app config
db_path = app.config['SQLALCHEMY_DATABASE_URI'].replace('sqlite:///', '')

print(f'Database path: {db_path}')

# Connect to SQLite database directly
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

try:
    # Check if role column exists
    cursor.execute("PRAGMA table_info(users)")
    columns = [column[1] for column in cursor.fetchall()]
    
    if 'role' not in columns:
        print('Adding role column to users table...')
        cursor.execute("ALTER TABLE users ADD COLUMN role VARCHAR(50) DEFAULT 'user'")
        conn.commit()
        print('Role column added successfully')
    else:
        print('Role column already exists')
    
    # Verify the column was added
    cursor.execute("PRAGMA table_info(users)")
    columns = [column[1] for column in cursor.fetchall()]
    print(f'Current columns: {columns}')
    
except Exception as e:
    print(f'Error: {e}')
    conn.rollback()
finally:
    conn.close()
