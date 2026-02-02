#!/usr/bin/env python3
"""
Send Daily Summary Email with attachments:
- HTML report
- TXT file with all extracted emails and details
"""

import os
import sys
import sqlite3
import smtplib
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders

load_dotenv()

class SummaryEmailWithDetails:
    def __init__(self):
        self.db_path = Path('data/leads.db')
        self.gmail = os.getenv('FROM_EMAIL', 'structcrew@gmail.com')
        self.gmail_pass = os.getenv('GMAIL_APP_PASSWORD', '')
        self.report_email = 'structcrew@gmail.com'
    
    def get_email_details(self):
        """Get all sent emails from database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT email, source_post, status, sent_at 
                FROM emails 
                WHERE status='sent' 
                ORDER BY sent_at DESC
            """)
            
            emails = cursor.fetchall()
            conn.close()
            return emails
        except:
            return []
    
    def get_posts_count(self):
        """Get total posts"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM raw_posts")
            count = cursor.fetchone()[0]
            conn.close()
            return count
        except:
            return 0
    
    def get_email_stats(self):
        """Get email stats"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("SELECT COUNT(*) FROM emails WHERE status='sent'")
            sent = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM emails WHERE status='pending'")
            pending = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM emails")
            total = cursor.fetchone()[0]
            
            conn.close()
            return {'sent': sent, 'pending': pending, 'total': total}
        except:
            return {'sent': 0, 'pending': 0, 'total': 0}
    
    def create_details_txt(self):
        """Create text file with all details"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"data/email_details_{timestamp}.txt"
        
        emails = self.get_email_details()
        posts_count = self.get_posts_count()
        stats = self.get_email_stats()
        
        with open(filename, 'w') as f:
            f.write("="*70 + "\n")
            f.write("STRUCTCREW LEAD GENERATION - EMAIL DETAILS REPORT\n")
            f.write("="*70 + "\n\n")
            
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}\n")
            f.write(f"Report Period: {datetime.now().strftime('%Y-%m-%d')}\n\n")
            
            # Summary stats
            f.write("SUMMARY STATISTICS\n")
            f.write("-"*70 + "\n")
            f.write(f"Total Posts Scraped: {posts_count}\n")
            f.write(f"Total Emails Found: {stats['total']}\n")
            f.write(f"Emails Sent: {stats['sent']}\n")
            f.write(f"Emails Pending: {stats['pending']}\n")
            f.write(f"Delivery Rate: {(stats['sent']/stats['total']*100):.1f}%\n\n")
            
            # Detailed email list
            f.write("SENT EMAILS DETAILS\n")
            f.write("-"*70 + "\n")
            f.write(f"{'Email':<40} {'Status':<10} {'Sent At':<20}\n")
            f.write("-"*70 + "\n")
            
            for email, post_id, status, sent_at in emails:
                sent_time = sent_at[:10] if sent_at else 'N/A'
                f.write(f"{email:<40} {status:<10} {sent_time:<20}\n")
            
            f.write("\n" + "="*70 + "\n")
            f.write("END OF REPORT\n")
            f.write("="*70 + "\n")
        
        return filename
    
    def create_html_summary(self):
        """Create HTML summary"""
        stats = self.get_email_stats()
        posts = self.get_posts_count()
        
        html = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; background: #f5f5f5; }}
                .container {{ max-width: 700px; margin: 0 auto; background: white; padding: 30px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
                h1 {{ color: #1a73e8; border-bottom: 3px solid #1a73e8; padding-bottom: 10px; }}
                h2 {{ color: #333; margin-top: 25px; }}
                .stat-box {{ display: inline-block; background: #f0f7ff; border-left: 4px solid #1a73e8; padding: 15px; margin: 10px 10px 10px 0; border-radius: 4px; }}
                .stat-number {{ font-size: 28px; font-weight: bold; color: #1a73e8; }}
                .stat-label {{ font-size: 12px; color: #666; }}
                .success {{ color: #34a853; }}
                .pending {{ color: #fbbc04; }}
                .error {{ color: #ea4335; }}
                table {{ width: 100%; border-collapse: collapse; margin-top: 15px; }}
                th {{ background: #1a73e8; color: white; padding: 12px; text-align: left; }}
                td {{ padding: 10px; border-bottom: 1px solid #ddd; }}
                tr:nth-child(even) {{ background: #f9f9f9; }}
                .footer {{ color: #666; font-size: 12px; margin-top: 30px; padding-top: 20px; border-top: 1px solid #ddd; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>📊 StructCrew Daily Summary Report</h1>
                <p>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}</p>
                
                <h2>Campaign Performance</h2>
                <div class="stat-box">
                    <div class="stat-number">{posts}</div>
                    <div class="stat-label">Posts Scraped</div>
                </div>
                <div class="stat-box">
                    <div class="stat-number">{stats['total']}</div>
                    <div class="stat-label">Emails Found</div>
                </div>
                <div class="stat-box">
                    <div class="stat-number success">{stats['sent']}</div>
                    <div class="stat-label">Emails Sent</div>
                </div>
                <div class="stat-box">
                    <div class="stat-number pending">{stats['pending']}</div>
                    <div class="stat-label">Pending</div>
                </div>
                
                <h2>Key Metrics</h2>
                <table>
                    <tr>
                        <th>Metric</th>
                        <th>Value</th>
                    </tr>
                    <tr>
                        <td>Extraction Rate</td>
                        <td>{(stats['total']/posts*100):.1f}% (from posts)</td>
                    </tr>
                    <tr>
                        <td>Delivery Rate</td>
                        <td class="success">{(stats['sent']/stats['total']*100):.1f}% (of found emails)</td>
                    </tr>
                    <tr>
                        <td>Total in Database</td>
                        <td>{stats['total']} emails</td>
                    </tr>
                </table>
                
                <div class="footer">
                    <p><strong>Note:</strong> Detailed email list is attached in the text file.</p>
                    <p>Repository: https://github.com/yashrakhiani/sc-cloud</p>
                    <p>System: StructCrew Lead Generation</p>
                </div>
            </div>
        </body>
        </html>
        """
        return html
    
    def send_email_with_attachment(self):
        """Send summary email with text file attachment"""
        if not self.gmail_pass:
            print("[ERROR] GMAIL_APP_PASSWORD not set")
            return False
        
        try:
            # Create details file
            details_file = self.create_details_txt()
            print(f"[OK] Created details file: {details_file}")
            
            # Create email message
            msg = MIMEMultipart()
            msg['Subject'] = f"[StructCrew] Daily Campaign Summary - {datetime.now().strftime('%Y-%m-%d')}"
            msg['From'] = self.gmail
            msg['To'] = self.report_email
            
            # Attach HTML body
            html = self.create_html_summary()
            msg.attach(MIMEText(html, 'html'))
            
            # Attach details file
            with open(details_file, 'rb') as attachment:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(attachment.read())
            
            encoders.encode_base64(part)
            part.add_header('Content-Disposition', f'attachment; filename= {Path(details_file).name}')
            msg.attach(part)
            
            # Send
            with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
                server.login(self.gmail, self.gmail_pass)
                server.sendmail(self.gmail, [self.report_email], msg.as_string())
            
            print(f"[OK] Email sent to {self.report_email}")
            print(f"[OK] Attachments: {Path(details_file).name}")
            return True
            
        except Exception as e:
            print(f"[ERROR] Failed: {e}")
            return False
    
    def run(self):
        """Run reporter"""
        print("="*60)
        print("Summary Email with Details")
        print("="*60)
        print()
        
        # Get stats to display
        stats = self.get_email_stats()
        posts = self.get_posts_count()
        
        print(f"Posts: {posts}")
        print(f"Emails found: {stats['total']}")
        print(f"Emails sent: {stats['sent']}")
        print(f"Pending: {stats['pending']}")
        print()
        
        # Send email
        if self.send_email_with_attachment():
            print("[OK] Report sent successfully")
            return 0
        else:
            print("[ERROR] Failed to send report")
            return 1

if __name__ == "__main__":
    reporter = SummaryEmailWithDetails()
    sys.exit(reporter.run())
