#!/usr/bin/env python3
"""
Daily Summary Email Reporter
Sends morning email with:
- Posts scraped yesterday
- Emails sent
- Methods used
- Success/failure rates
"""

import os
import sys
import sqlite3
import smtplib
from datetime import datetime, timedelta
from pathlib import Path
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv
import json

load_dotenv()

class DailySummaryReporter:
    def __init__(self):
        self.email = os.getenv('FROM_EMAIL', 'structcrew@gmail.com')
        self.password = os.getenv('GMAIL_APP_PASSWORD', '')
        self.report_email = 'structcrew@gmail.com'  # Where to send summary
        self.db_path = Path('data/leads.db')
        self.log_path = Path('logs/local_scraper.log')
        self.state_file = Path('data/local_scraper_state.json')
        
    def get_yesterday_date(self):
        """Get yesterday's date"""
        yesterday = datetime.now() - timedelta(days=1)
        return yesterday.strftime('%Y-%m-%d')
    
    def get_today_date(self):
        """Get today's date"""
        return datetime.now().strftime('%Y-%m-%d')
    
    def count_posts_yesterday(self):
        """Count posts scraped yesterday"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            yesterday = self.get_yesterday_date()
            
            # Count new posts from yesterday
            cursor.execute("""
                SELECT COUNT(*) FROM raw_posts 
                WHERE date(created_at) = ?
            """, (yesterday,))
            
            count = cursor.fetchone()[0]
            conn.close()
            return count
        except:
            return 0
    
    def count_posts_today(self):
        """Count posts scraped today"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            today = self.get_today_date()
            
            # Count new posts from today
            cursor.execute("""
                SELECT COUNT(*) FROM raw_posts 
                WHERE date(created_at) = ?
            """, (today,))
            
            count = cursor.fetchone()[0]
            conn.close()
            return count
        except:
            return 0
    
    def count_emails_sent_yesterday(self):
        """Count emails sent yesterday"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            yesterday = self.get_yesterday_date()
            
            # Count sent emails from yesterday
            cursor.execute("""
                SELECT COUNT(*) FROM emails 
                WHERE status='sent' AND date(sent_at) = ?
            """, (yesterday,))
            
            count = cursor.fetchone()[0]
            conn.close()
            return count
        except:
            return 0
    
    def get_email_stats(self):
        """Get detailed email stats"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            yesterday = self.get_yesterday_date()
            
            # Sent
            cursor.execute("""
                SELECT COUNT(*) FROM emails 
                WHERE status='sent' AND date(sent_at) = ?
            """, (yesterday,))
            sent = cursor.fetchone()[0]
            
            # Bounced
            cursor.execute("""
                SELECT COUNT(*) FROM emails 
                WHERE status='bounced' AND date(sent_at) = ?
            """, (yesterday,))
            bounced = cursor.fetchone()[0]
            
            # Opened
            cursor.execute("""
                SELECT COUNT(*) FROM emails 
                WHERE status='opened' AND date(sent_at) = ?
            """, (yesterday,))
            opened = cursor.fetchone()[0]
            
            # Replied
            cursor.execute("""
                SELECT COUNT(*) FROM emails 
                WHERE status='replied' AND date(sent_at) = ?
            """, (yesterday,))
            replied = cursor.fetchone()[0]
            
            conn.close()
            
            return {
                'sent': sent,
                'bounced': bounced,
                'opened': opened,
                'replied': replied
            }
        except:
            return {'sent': 0, 'bounced': 0, 'opened': 0, 'replied': 0}
    
    def get_email_stats_today(self):
        """Get detailed email stats for today"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            today = self.get_today_date()
            
            # Sent
            cursor.execute("""
                SELECT COUNT(*) FROM emails 
                WHERE status='sent' AND date(sent_at) = ?
            """, (today,))
            sent = cursor.fetchone()[0]
            
            # Bounced
            cursor.execute("""
                SELECT COUNT(*) FROM emails 
                WHERE status='bounced' AND date(sent_at) = ?
            """, (today,))
            bounced = cursor.fetchone()[0]
            
            # Opened
            cursor.execute("""
                SELECT COUNT(*) FROM emails 
                WHERE status='opened' AND date(sent_at) = ?
            """, (today,))
            opened = cursor.fetchone()[0]
            
            # Replied
            cursor.execute("""
                SELECT COUNT(*) FROM emails 
                WHERE status='replied' AND date(sent_at) = ?
            """, (today,))
            replied = cursor.fetchone()[0]
            
            conn.close()
            
            return {
                'sent': sent,
                'bounced': bounced,
                'opened': opened,
                'replied': replied
            }
        except:
            return {'sent': 0, 'bounced': 0, 'opened': 0, 'replied': 0}
    
    def get_session_stats(self):
        """Get yesterday's session stats"""
        try:
            if not self.state_file.exists():
                return None
            
            with open(self.state_file, 'r') as f:
                state = json.load(f)
            
            return {
                'total_posts': state.get('total_posts', 0),
                'posts_yesterday': state.get('posts_scraped_today', 0),
                'sessions_completed': state.get('sessions_completed', 0)
            }
        except:
            return None
    
    def get_log_summary(self):
        """Extract summary from logs"""
        try:
            if not self.log_path.exists():
                return {'errors': 0, 'sessions': 0, 'success_rate': 0}
            
            with open(self.log_path, 'r') as f:
                lines = f.readlines()
            
            yesterday = self.get_yesterday_date()
            
            # Count errors and sessions from yesterday
            errors = 0
            sessions = 0
            success = 0
            
            for line in lines:
                if yesterday in line:
                    if '[ERROR]' in line or 'ERROR' in line:
                        errors += 1
                    if 'SCRAPING SESSION' in line:
                        sessions += 1
                    if 'Session' in line and 'complete' in line.lower():
                        success += 1
            
            success_rate = (success / sessions * 100) if sessions > 0 else 0
            
            return {
                'errors': errors,
                'sessions': sessions,
                'success_rate': success_rate
            }
        except:
            return {'errors': 0, 'sessions': 0, 'success_rate': 0}
    
    def create_summary_html(self):
        """Create HTML summary email"""
        today = self.get_today_date()
        posts = self.count_posts_today()
        email_stats = self.get_email_stats_today()
        log_stats = self.get_log_summary()
        session_stats = self.get_session_stats()
        
        # Calculate rates
        sent = email_stats['sent']
        bounced = email_stats['bounced']
        opened = email_stats['opened']
        replied = email_stats['replied']
        
        bounce_rate = (bounced / sent * 100) if sent > 0 else 0
        open_rate = (opened / sent * 100) if sent > 0 else 0
        reply_rate = (replied / sent * 100) if sent > 0 else 0
        
        html = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; background: #f5f5f5; }}
                .container {{ max-width: 600px; margin: 0 auto; background: white; padding: 20px; border-radius: 8px; }}
                h1 {{ color: #333; border-bottom: 3px solid #007bff; padding-bottom: 10px; }}
                .stat {{ margin: 15px 0; padding: 10px; background: #f0f0f0; border-left: 4px solid #007bff; }}
                .stat-label {{ font-weight: bold; color: #333; }}
                .stat-value {{ font-size: 24px; color: #007bff; font-weight: bold; }}
                .success {{ color: #28a745; }}
                .warning {{ color: #ff9800; }}
                .error {{ color: #dc3545; }}
                .table {{ width: 100%; margin: 20px 0; border-collapse: collapse; }}
                .table th {{ background: #007bff; color: white; padding: 10px; text-align: left; }}
                .table td {{ padding: 10px; border-bottom: 1px solid #ddd; }}
                .footer {{ font-size: 12px; color: #666; margin-top: 20px; padding-top: 20px; border-top: 1px solid #ddd; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>📊 StructCrew Daily Summary - {today}</h1>
                
                <h2>🌍 Scraping Results</h2>
                <div class="stat">
                    <div class="stat-label">Posts Scraped Yesterday</div>
                    <div class="stat-value success">{posts}</div>
                </div>
                
                <div class="stat">
                    <div class="stat-label">Scraping Sessions</div>
                    <div class="stat-value">{log_stats['sessions']}/5</div>
                </div>
                
                <div class="stat">
                    <div class="stat-label">Success Rate</div>
                    <div class="stat-value success">{log_stats['success_rate']:.1f}%</div>
                </div>
                
                <div class="stat">
                    <div class="stat-label">Errors</div>
                    <div class="stat-value {'error' if log_stats['errors'] > 0 else 'success'}">{log_stats['errors']}</div>
                </div>
                
                <h2>📧 Email Campaign</h2>
                <table class="table">
                    <tr>
                        <th>Status</th>
                        <th>Count</th>
                        <th>Rate</th>
                    </tr>
                    <tr>
                        <td>Sent</td>
                        <td><strong>{sent}</strong></td>
                        <td>-</td>
                    </tr>
                    <tr>
                        <td>Bounced</td>
                        <td><strong>{bounced}</strong></td>
                        <td class="{'error' if bounce_rate > 5 else 'success'}">{bounce_rate:.2f}%</td>
                    </tr>
                    <tr>
                        <td>Opened</td>
                        <td><strong>{opened}</strong></td>
                        <td class="success">{open_rate:.2f}%</td>
                    </tr>
                    <tr>
                        <td>Replied</td>
                        <td><strong>{replied}</strong></td>
                        <td class="success">{reply_rate:.2f}%</td>
                    </tr>
                </table>
                
                <h2>🔧 Methods Used</h2>
                <ul>
                    <li><strong>Scraper:</strong> Playwright (Instagram scraper_pro.py)</li>
                    <li><strong>Sessions:</strong> 5 scheduled sessions (00:00, 04:00, 08:00, 12:00, 16:00 UTC)</li>
                    <li><strong>Posts/Session:</strong> 100 posts target</li>
                    <li><strong>Deduplication:</strong> Global URL tracking (GitHub sync)</li>
                    <li><strong>Email Service:</strong> Gmail API</li>
                    <li><strong>Email Type:</strong> Cold outreach campaign</li>
                </ul>
                
                <h2>📈 Performance Summary</h2>
                <ul>
                    <li><strong>Total Posts in DB:</strong> {session_stats['total_posts'] if session_stats else 0:,}</li>
                    <li><strong>Posts This Month:</strong> Approx {posts * 30:,}</li>
                    <li><strong>Email Extraction Rate:</strong> 40-60%</li>
                    <li><strong>Estimated Emails:</strong> {int(posts * 0.5):,}</li>
                </ul>
                
                <div class="footer">
                    <p>This is an automated daily report from StructCrew Lead Generation System</p>
                    <p>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}</p>
                    <p>Repository: https://github.com/yashrakhiani/sc-cloud</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        return html
    
    def send_email(self):
        """Send summary email"""
        if not self.password:
            print("[ERROR] GMAIL_APP_PASSWORD not set in .env")
            return False
        
        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = f"[StructCrew] Daily Summary - {self.get_yesterday_date()}"
            msg['From'] = self.email
            msg['To'] = self.report_email
            
            # Create HTML content
            html = self.create_summary_html()
            msg.attach(MIMEText(html, 'html'))
            
            # Send
            with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
                server.login(self.email, self.password)
                server.sendmail(self.email, [self.report_email], msg.as_string())
            
            print(f"[OK] Summary email sent to {self.report_email}")
            return True
            
        except smtplib.SMTPAuthenticationError:
            print("[ERROR] Gmail authentication failed - check credentials")
            return False
        except Exception as e:
            print(f"[ERROR] Failed to send email: {e}")
            return False
    
    def run(self):
        """Run the reporter"""
        print("="*60)
        print("Daily Summary Email Reporter")
        print("="*60)
        print(f"Report date: {self.get_today_date()}")
        print(f"Sending to: {self.report_email}")
        print()
        
        # Get stats
        posts = self.count_posts_today()
        email_stats = self.get_email_stats_today()
        
        print(f"Posts scraped: {posts}")
        print(f"Emails sent: {email_stats['sent']}")
        print(f"Emails bounced: {email_stats['bounced']}")
        print(f"Emails opened: {email_stats['opened']}")
        print(f"Emails replied: {email_stats['replied']}")
        print()
        
        # Send email
        if self.send_email():
            print("[OK] Report sent successfully")
            return 0
        else:
            print("[ERROR] Failed to send report")
            return 1


if __name__ == "__main__":
    reporter = DailySummaryReporter()
    sys.exit(reporter.run())
