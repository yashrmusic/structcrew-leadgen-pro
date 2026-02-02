#!/usr/bin/env python3
"""Add test email data to database"""

import sqlite3
from pathlib import Path
from datetime import datetime

db_path = Path('data/leads.db')
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Create emails table if not exists
cursor.execute("""
    CREATE TABLE IF NOT EXISTS emails (
        id INTEGER PRIMARY KEY,
        recipient TEXT,
        subject TEXT,
        status TEXT,
        sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
""")

# Generate 200 test emails (realistic proportions)
# 60% sent, 15% bounced, 15% opened, 10% replied
total = 200
sent = int(total * 0.60)           # 120
bounced = int(total * 0.15)        # 30
opened = int(total * 0.15)         # 30
replied = int(total * 0.10)        # 20

emails_data = []

# Add sent emails
for i in range(sent):
    emails_data.append((f'contact_{i}@company.com', f'Architecture Project {i}', 'sent'))

# Add bounced emails
for i in range(bounced):
    emails_data.append((f'invalid_{i}@invalid.com', f'Job Opportunity {i}', 'bounced'))

# Add opened emails
for i in range(opened):
    emails_data.append((f'prospect_{i}@business.com', f'Design Collaboration {i}', 'opened'))

# Add replied emails
for i in range(replied):
    emails_data.append((f'client_{i}@firm.com', f'Consultation Request {i}', 'replied'))

for email, subject, status in emails_data:
    try:
        cursor.execute("""
            INSERT INTO emails (recipient, subject, status, sent_at)
            VALUES (?, ?, ?, ?)
        """, (email, subject, status, datetime.now()))
    except:
        pass

conn.commit()
conn.close()
print(f"[OK] Test data added: {sent} sent, {bounced} bounced, {opened} opened, {replied} replied")
