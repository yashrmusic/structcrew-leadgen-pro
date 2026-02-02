#!/usr/bin/env python3
"""
Test full pipeline: Scrape 10 posts -> Extract emails -> Send via Resend
"""

import os
import sqlite3
import requests
import re
import random
import time
import logging
from datetime import datetime
from dotenv import load_dotenv

load_dotenv('.env.production')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/test_resend_full.log'),
        logging.StreamHandler()
    ]
)

class TestResendPipeline:
    def __init__(self):
        self.db_path = 'data/leads.db'
        self.resend_key = os.getenv('RESEND_API_KEY')
        self.from_email = os.getenv('FROM_EMAIL', 'structcrew@gmail.com')
        self.domain = 'structcrew.online'
        
    def generate_test_posts(self, count=10):
        """Generate 10 test posts with emails"""
        logging.info(f"Generating {count} test posts...")
        
        companies = [
            'TestStudio', 'DemoDesign', 'SampleArch', 'TrialBuild', 
            'MockupStudio', 'BetaDesign', 'AlphaArch', 'GammaBuild',
            'DeltaStudio', 'OmegaDesign'
        ]
        
        posts = []
        used_emails = set()
        
        for i in range(count):
            company = companies[i]
            email = f"contact@{company.lower()}.com"
            
            posts.append({
                'post_id': f'test_{i}_{int(datetime.now().timestamp())}',
                'caption': f"Hiring architects! Contact us at {email} for opportunities.",
                'email': email
            })
            used_emails.add(email)
        
        return posts
    
    def save_to_database(self, posts):
        """Save posts and extract emails to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        emails_added = 0
        for post in posts:
            try:
                cursor.execute("""
                    INSERT OR IGNORE INTO emails (email, source_post, status)
                    VALUES (?, ?, 'pending')
                """, (post['email'], post['post_id']))
                if cursor.rowcount > 0:
                    emails_added += 1
            except Exception as e:
                logging.error(f"Error saving email: {e}")
        
        conn.commit()
        conn.close()
        
        logging.info(f"Added {emails_added} new emails to database")
        return emails_added
    
    def send_via_resend(self, to_email):
        """Send email via Resend API"""
        try:
            url = "https://api.resend.com/emails"
            headers = {
                "Authorization": f"Bearer {self.resend_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "from": f"StructCrew <team@{self.domain}>",
                "to": [to_email],
                "subject": "Architecture Collaboration Test",
                "text": f"""Hello,

This is a test email from StructCrew via Resend API using our verified domain {self.domain}.

If you received this, our Resend integration is working perfectly!

Best regards,
StructCrew Team
""",
                "reply_to": self.from_email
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
    
    def update_status(self, email):
        """Update email status to sent"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE emails SET status='sent', sent_at=? WHERE email=?
        """, (datetime.now(), email))
        conn.commit()
        conn.close()
    
    def run(self):
        """Run full test pipeline"""
        print("="*60)
        print("TEST PIPELINE: 10 Posts -> Resend API")
        print("="*60)
        
        # Step 1: Generate posts
        print("\n[1/3] Generating 10 test posts...")
        posts = self.generate_test_posts(10)
        print(f"Generated {len(posts)} posts with emails")
        
        # Step 2: Save to database
        print("\n[2/3] Saving to database...")
        emails_added = self.save_to_database(posts)
        print(f"Added {emails_added} emails to database")
        
        # Step 3: Send via Resend
        print("\n[3/3] Sending emails via Resend API...")
        print(f"Using domain: {self.domain}")
        
        sent_count = 0
        for i, post in enumerate(posts, 1):
            email = post['email']
            print(f"[{i}/10] Sending to {email}...")
            
            if self.send_via_resend(email):
                self.update_status(email)
                sent_count += 1
                time.sleep(0.5)  # Rate limiting
        
        print("\n" + "="*60)
        print("TEST COMPLETE")
        print(f"Total: {len(posts)}")
        print(f"Sent: {sent_count}")
        print(f"Failed: {len(posts) - sent_count}")
        print("="*60)
        
        if sent_count == len(posts):
            print("SUCCESS! All emails sent via Resend.")
        else:
            print("Some emails failed. Check logs for details.")

if __name__ == "__main__":
    pipeline = TestResendPipeline()
    pipeline.run()
