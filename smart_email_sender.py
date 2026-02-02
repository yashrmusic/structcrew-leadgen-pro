#!/usr/bin/env python3
"""
Smart Email Sender with Rate Limiting
- Respects Gmail's 300/day limit
- Exponential backoff on rate limit
- Configurable delays between sends
- Batch processing with intervals
"""

import os
import sys
import sqlite3
import smtplib
import time
import random
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

load_dotenv()

class SmartEmailSender:
    def __init__(self):
        self.db_path = Path('data/leads.db')
        self.gmail = os.getenv('FROM_EMAIL', 'structcrew@gmail.com')
        self.gmail_pass = os.getenv('GMAIL_APP_PASSWORD', '')
        
        # Gmail limits
        self.daily_limit = 300  # Regular account: 300/day, Workspace: 500/day
        self.batch_size = 50    # Send 50 emails per batch
        self.delay_between_emails = 5  # 5 seconds between emails (prevents rate limiting)
        self.delay_between_batches = 600  # 10 minutes between batches
        
        self.sent_today = 0
        self.failed_emails = []
    
    def get_pending_emails(self):
        """Get all unsent emails"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT id, email FROM emails 
                WHERE status='pending' 
                LIMIT ?
            """, (self.daily_limit,))
            
            emails = cursor.fetchall()
            conn.close()
            return emails
        except:
            return []
    
    def mark_sent(self, email_id):
        """Mark email as sent"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE emails SET status='sent', sent_at=? WHERE id=?
            """, (datetime.now(), email_id))
            conn.commit()
            conn.close()
        except:
            pass
    
    def mark_failed(self, email_id, reason='rate_limit'):
        """Mark email as failed"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE emails SET status='failed' WHERE id=?
            """, (email_id,))
            conn.commit()
            conn.close()
        except:
            pass
    
    def send_email(self, to_email, retry_count=0):
        """Send single email with exponential backoff"""
        max_retries = 3
        
        try:
            msg = MIMEMultipart('alternative')
            msg['Subject'] = "Architecture Project Collaboration Opportunity"
            msg['From'] = self.gmail
            msg['To'] = to_email
            
            body = """Hello,

I found your profile while researching architecture projects and would love to discuss potential collaboration opportunities.

Looking forward to hearing from you.

Best regards,
StructCrew Lead Generation
https://github.com/yashrakhiani/sc-cloud
"""
            
            msg.attach(MIMEText(body, 'plain'))
            
            # Send with timeout
            with smtplib.SMTP_SSL('smtp.gmail.com', 465, timeout=30) as server:
                server.login(self.gmail, self.gmail_pass)
                server.sendmail(self.gmail, [to_email], msg.as_string())
            
            return True
            
        except smtplib.SMTPServerAuthError:
            print(f"[AUTH ERROR] Check Gmail credentials")
            return False
            
        except smtplib.SMTPException as e:
            if '550' in str(e) and 'Daily user sending limit' in str(e):
                print(f"[RATE LIMIT] Daily limit reached - resuming tomorrow")
                return False
            elif '421' in str(e) or '429' in str(e):
                # Rate limited - exponential backoff
                if retry_count < max_retries:
                    wait_time = (2 ** retry_count) * 10  # 10s, 20s, 40s
                    print(f"[RATE LIMITED] Waiting {wait_time}s before retry...")
                    time.sleep(wait_time)
                    return self.send_email(to_email, retry_count + 1)
                else:
                    print(f"[FAILED] {to_email} - Max retries exceeded")
                    return False
            else:
                print(f"[ERROR] {to_email}: {e}")
                return False
        
        except Exception as e:
            print(f"[ERROR] {to_email}: {e}")
            return False
    
    def send_batch(self, emails, batch_num):
        """Send batch with smart delays"""
        print(f"\n[BATCH {batch_num}] Sending {len(emails)} emails...")
        print(f"Delay between emails: {self.delay_between_emails}s")
        
        batch_sent = 0
        
        for i, (email_id, email) in enumerate(emails):
            if self.sent_today >= self.daily_limit:
                print(f"[LIMIT] Reached daily limit ({self.daily_limit})")
                break
            
            print(f"  [{i+1}/{len(emails)}] Sending to {email}...", end=' ')
            
            if self.send_email(email):
                self.mark_sent(email_id)
                self.sent_today += 1
                batch_sent += 1
                print("OK")
            else:
                self.mark_failed(email_id)
                self.failed_emails.append(email)
                print("FAILED")
            
            # Delay between emails (prevents rate limiting)
            if i < len(emails) - 1:
                time.sleep(self.delay_between_emails)
        
        return batch_sent
    
    def run(self):
        """Run smart sender"""
        print("="*60)
        print("Smart Email Sender (Rate-Limited)")
        print("="*60)
        print(f"Gmail: {self.gmail}")
        print(f"Daily Limit: {self.daily_limit}")
        print(f"Delay/email: {self.delay_between_emails}s")
        print(f"Batch size: {self.batch_size}")
        print()
        
        emails = self.get_pending_emails()
        
        if not emails:
            print("[INFO] No pending emails")
            return 0
        
        print(f"Found {len(emails)} pending emails")
        print()
        
        # Process in batches
        batch_num = 1
        for i in range(0, len(emails), self.batch_size):
            if self.sent_today >= self.daily_limit:
                print(f"\n[LIMIT] Daily limit reached")
                break
            
            batch = emails[i:i+self.batch_size]
            batch_sent = self.send_batch(batch, batch_num)
            
            if batch_sent == 0:
                print("[STOP] Rate limit detected")
                break
            
            # Wait between batches
            if i + self.batch_size < len(emails) and self.sent_today < self.daily_limit:
                print(f"\n[WAIT] Resting {self.delay_between_batches}s between batches...")
                time.sleep(self.delay_between_batches)
            
            batch_num += 1
        
        # Summary
        print("\n" + "="*60)
        print(f"Session Summary")
        print("="*60)
        print(f"Emails sent: {self.sent_today}/{self.daily_limit}")
        print(f"Failed: {len(self.failed_emails)}")
        print(f"Remaining pending: {len(emails) - self.sent_today}")
        print("="*60)
        
        return 0

if __name__ == "__main__":
    sender = SmartEmailSender()
    sys.exit(sender.run())
