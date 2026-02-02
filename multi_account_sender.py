#!/usr/bin/env python3
"""
Multi-Account Email Sender
Distribute emails across multiple Gmail accounts to bypass daily limits
"""

import os
import sys
import sqlite3
import smtplib
import time
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

load_dotenv()

class MultiAccountSender:
    def __init__(self):
        self.db_path = Path('data/leads.db')
        
        # Load multiple Gmail accounts from .env
        self.accounts = self.load_accounts()
        self.current_account_idx = 0
        self.delay_between_emails = 3
        
        print(f"[INFO] Loaded {len(self.accounts)} Gmail accounts")
    
    def load_accounts(self):
        """Load multiple Gmail accounts from environment"""
        accounts = []
        
        # Primary account (always available)
        primary = {
            'email': os.getenv('FROM_EMAIL', 'structcrew@gmail.com'),
            'password': os.getenv('GMAIL_APP_PASSWORD', '')
        }
        if primary['email'] and primary['password']:
            accounts.append(primary)
        
        # Secondary accounts (optional)
        for i in range(2, 6):  # Support up to 5 accounts
            email = os.getenv(f'GMAIL_EMAIL_{i}')
            password = os.getenv(f'GMAIL_PASSWORD_{i}')
            if email and password:
                accounts.append({'email': email, 'password': password})
        
        return accounts
    
    def get_next_account(self):
        """Rotate to next account"""
        account = self.accounts[self.current_account_idx]
        self.current_account_idx = (self.current_account_idx + 1) % len(self.accounts)
        return account
    
    def get_pending_emails(self, limit=100):
        """Get pending emails"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT id, email FROM emails 
                WHERE status='pending' 
                LIMIT ?
            """, (limit,))
            
            emails = cursor.fetchall()
            conn.close()
            return emails
        except:
            return []
    
    def mark_sent(self, email_id, from_account):
        """Mark email as sent"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE emails SET status='sent', sent_at=?, sent_by=? WHERE id=?
            """, (datetime.now(), from_account, email_id))
            conn.commit()
            conn.close()
        except:
            pass
    
    def send_email(self, account, to_email):
        """Send email from specific account"""
        try:
            msg = MIMEMultipart('alternative')
            msg['Subject'] = "Architecture Project Collaboration"
            msg['From'] = account['email']
            msg['To'] = to_email
            
            body = f"""Hello,

I'm reaching out from {account['email']} regarding architecture collaboration opportunities.

Would love to discuss potential projects.

Best regards,
StructCrew
"""
            
            msg.attach(MIMEText(body, 'plain'))
            
            with smtplib.SMTP_SSL('smtp.gmail.com', 465, timeout=30) as server:
                server.login(account['email'], account['password'])
                server.sendmail(account['email'], [to_email], msg.as_string())
            
            return True
            
        except smtplib.SMTPException as e:
            if '550' in str(e) and 'Daily' in str(e):
                print(f"  [LIMIT] {account['email']} daily limit reached")
                return False
            elif '421' in str(e) or '429' in str(e):
                print(f"  [RATE LIMITED] {account['email']}")
                return False
            else:
                print(f"  [ERROR] {account['email']}: {e}")
                return False
        except Exception as e:
            print(f"  [ERROR] {account['email']}: {e}")
            return False
    
    def run(self):
        """Run multi-account sender"""
        print("="*60)
        print("Multi-Account Email Sender")
        print("="*60)
        print(f"Accounts: {len(self.accounts)}")
        for i, acc in enumerate(self.accounts):
            print(f"  {i+1}. {acc['email']}")
        print()
        
        if not self.accounts:
            print("[ERROR] No Gmail accounts configured")
            return 1
        
        emails = self.get_pending_emails(limit=300)
        
        if not emails:
            print("[INFO] No pending emails")
            return 0
        
        print(f"Sending {len(emails)} emails across {len(self.accounts)} accounts")
        print()
        
        sent = 0
        failed = 0
        
        for i, (email_id, to_email) in enumerate(emails):
            account = self.get_next_account()
            
            print(f"[{i+1}/{len(emails)}] {account['email']} -> {to_email}...", end=' ')
            
            if self.send_email(account, to_email):
                self.mark_sent(email_id, account['email'])
                sent += 1
                print("OK")
            else:
                failed += 1
                print("FAILED")
            
            time.sleep(self.delay_between_emails)
        
        print("\n" + "="*60)
        print(f"Sent: {sent}")
        print(f"Failed: {failed}")
        print(f"Rate: {sent}/{len(emails)} ({sent/len(emails)*100:.1f}%)")
        print("="*60)
        
        return 0

if __name__ == "__main__":
    sender = MultiAccountSender()
    sys.exit(sender.run())
