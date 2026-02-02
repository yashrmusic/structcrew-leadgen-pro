#!/usr/bin/env python3
"""
Send pending emails using Resend API (bypassing Gmail limits)
"""

import os
import sqlite3
import requests
import time
import random
import logging
from datetime import datetime
from dotenv import load_dotenv

load_dotenv('.env.production')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/resend_sender.log'),
        logging.StreamHandler()
    ]
)

def get_email_body():
    """Get email body template"""
    return """Hello,

I came across your architecture studio while researching current projects and would love to explore potential collaboration opportunities.

StructCrew specializes in helping architecture firms streamline their operations and connect with new clients. We'd be happy to discuss how we might support your growth.

Would you be available for a brief call this week?

Best regards,
StructCrew Team

---
To unsubscribe, reply with "unsubscribe"
"""

def send_via_resend(api_key, from_email, to_email):
    """Send email via Resend API"""
    try:
        url = "https://api.resend.com/emails"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "from": f"StructCrew <onboarding@resend.dev>",
            "to": [to_email],
            "subject": "Architecture Project Collaboration Opportunity",
            "text": get_email_body(),
            "reply_to": from_email
        }
        
        response = requests.post(url, json=payload, headers=headers, timeout=30)
        
        if response.status_code in [200, 202]:
            result = response.json()
            logging.info(f"Sent to {to_email}: {result.get('id', 'OK')}")
            return True
        else:
            logging.error(f"Failed to send to {to_email}: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        logging.error(f"Exception sending to {to_email}: {e}")
        return False

def main():
    # Get credentials
    resend_key = os.getenv('RESEND_API_KEY')
    from_email = os.getenv('FROM_EMAIL', 'structcrew@gmail.com')
    db_path = 'data/leads.db'
    
    if not resend_key:
        print("ERROR: RESEND_API_KEY not found in environment")
        return
    
    # Connect to database
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Get pending emails
    cursor.execute("SELECT email FROM emails WHERE status = 'pending' ORDER BY id")
    pending = [row[0] for row in cursor.fetchall()]
    
    print(f"Found {len(pending)} pending emails to send")
    
    if not pending:
        print("No pending emails to send")
        conn.close()
        return
    
    # Send emails
    sent_count = 0
    failed_count = 0
    
    for i, email in enumerate(pending, 1):
        print(f"[{i}/{len(pending)}] Sending to {email}...")
        
        if send_via_resend(resend_key, from_email, email):
            # Update status
            cursor.execute("""
                UPDATE emails SET status='sent', sent_at=? WHERE email=?
            """, (datetime.now(), email))
            conn.commit()
            sent_count += 1
            
            # Rate limiting - Resend allows 100 emails/second on free tier
            time.sleep(random.uniform(0.5, 1.5))
        else:
            failed_count += 1
            # Don't update status on failure
    
    conn.close()
    
    print("\n" + "="*50)
    print(f"SENDING COMPLETE")
    print(f"Total attempted: {len(pending)}")
    print(f"Successfully sent: {sent_count}")
    print(f"Failed: {failed_count}")
    print("="*50)

if __name__ == "__main__":
    main()
