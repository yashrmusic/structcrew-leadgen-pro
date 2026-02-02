#!/usr/bin/env python3
"""
Send pending emails using Brevo SMTP Relay
"""

import os
import sqlite3
import smtplib
import time
import random
import logging
from datetime import datetime
from dotenv import load_dotenv
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

load_dotenv('.env.production')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/brevo_sender.log'),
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

def send_via_brevo_smtp(smtp_user, smtp_pass, from_email, to_email):
    """Send email via Brevo SMTP Relay"""
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = "Architecture Project Collaboration Opportunity"
        msg['From'] = from_email
        msg['To'] = to_email
        
        body = get_email_body()
        msg.attach(MIMEText(body, 'plain'))
        
        # Connect to Brevo SMTP
        server = smtplib.SMTP('smtp-relay.brevo.com', 587)
        server.starttls()
        server.login(smtp_user, smtp_pass)
        server.sendmail(from_email, [to_email], msg.as_string())
        server.quit()
        
        logging.info(f"Sent to {to_email}")
        return True
            
    except Exception as e:
        logging.error(f"Failed to send to {to_email}: {e}")
        return False

def main():
    # Get credentials from environment
    smtp_user = os.getenv('BREVO_SMTP_USER', '970da5001@smtp-brevo.com')
    smtp_pass = os.getenv('BREVO_SMTP_PASS', 'QDIVqGhTU8s1C9N7')
    from_email = os.getenv('FROM_EMAIL', 'structcrew@gmail.com')
    db_path = 'data/leads.db'
    
    print(f"Using Brevo SMTP: {smtp_user}")
    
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
        
        if send_via_brevo_smtp(smtp_user, smtp_pass, from_email, email):
            # Update status
            cursor.execute("""
                UPDATE emails SET status='sent', sent_at=? WHERE email=?
            """, (datetime.now(), email))
            conn.commit()
            sent_count += 1
            
            # Rate limiting - Brevo free tier allows 300 emails/day
            time.sleep(random.uniform(1, 2))
        else:
            failed_count += 1
    
    conn.close()
    
    print("\n" + "="*50)
    print(f"SENDING COMPLETE")
    print(f"Total attempted: {len(pending)}")
    print(f"Successfully sent: {sent_count}")
    print(f"Failed: {failed_count}")
    print("="*50)

if __name__ == "__main__":
    main()
