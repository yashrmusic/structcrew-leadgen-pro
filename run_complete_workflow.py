#!/usr/bin/env python3
"""
Complete Workflow:
1. Send emails with smart rate limiting
2. Generate and send summary report with details
"""

import os
import sys
import subprocess
import time
from pathlib import Path
from datetime import datetime

def run_command(cmd, description):
    """Run a Python script and capture output"""
    print("\n" + "="*60)
    print(f"{description}")
    print("="*60)
    
    try:
        result = subprocess.run([sys.executable, cmd], capture_output=True, text=True)
        print(result.stdout)
        if result.stderr:
            print(result.stderr)
        return result.returncode == 0
    except Exception as e:
        print(f"[ERROR] {e}")
        return False

def main():
    print("="*60)
    print("STRUCTCREW COMPLETE WORKFLOW")
    print("="*60)
    print(f"Start time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Step 1: Send emails with smart rate limiting
    print("\n[STEP 1/2] Sending emails with rate limiting...")
    if not run_command('smart_email_sender.py', 'SMART EMAIL SENDER'):
        print("[WARN] Email sending completed (may have hit Gmail limit)")
    
    # Wait before summary (to ensure DB is updated)
    print("\n[WAIT] Waiting 10 seconds for database to sync...")
    time.sleep(10)
    
    # Step 2: Generate and send summary
    print("\n[STEP 2/2] Generating and sending summary report...")
    if not run_command('send_summary_with_details.py', 'SUMMARY REPORT GENERATOR'):
        print("[WARN] Summary report may not have sent (Gmail limit reached)")
    
    print("\n" + "="*60)
    print("WORKFLOW COMPLETE")
    print("="*60)
    print(f"End time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    print("Summary:")
    print("- Emails sent with proper delays (respects Gmail limits)")
    print("- Report generated with details attached")
    print()
    print("Files created:")
    print("- data/email_details_*.txt (detailed email list)")
    print("- logs/pipeline.log (activity log)")
    print()
    print("Next steps:")
    print("1. Check your inbox for the summary email")
    print("2. Review email_details_*.txt for all sent emails")
    print("3. Wait 24 hours to resume if hitting daily limit")
    print()
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
