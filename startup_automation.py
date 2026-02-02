#!/usr/bin/env python3
"""
Boot-time Automation Script
Runs whenever laptop starts - scrapes 200+ leads and sends summary
"""

import os
import sys
import subprocess
import time
import json
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

class StartupAutomation:
    def __init__(self):
        self.root_path = Path(__file__).parent
        self.scraper_script = self.root_path / "1_scraper" / "scraper_pro.py"
        self.email_script = self.root_path / "daily_summary_email.py"
        self.state_file = self.root_path / "data" / "startup_state.json"
        self.log_file = self.root_path / "logs" / "startup_automation.log"
        
    def log(self, message):
        """Log to file and console"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_msg = f"[{timestamp}] {message}"
        print(log_msg)
        
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.log_file, "a") as f:
            f.write(log_msg + "\n")
    
    def is_already_running_today(self):
        """Check if already ran today"""
        if not self.state_file.exists():
            return False
        
        try:
            with open(self.state_file, "r") as f:
                state = json.load(f)
            
            last_run = state.get("last_run_date")
            today = datetime.now().strftime("%Y-%m-%d")
            
            return last_run == today and state.get("completed", False)
        except:
            return False
    
    def save_state(self, status="running"):
        """Save automation state"""
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        
        state = {
            "last_run_date": datetime.now().strftime("%Y-%m-%d"),
            "last_run_time": datetime.now().strftime("%H:%M:%S"),
            "status": status,
            "completed": status == "completed"
        }
        
        with open(self.state_file, "w") as f:
            json.dump(state, f, indent=2)
    
    def run_scraper(self):
        """Run scraper for 200+ leads"""
        self.log("="*60)
        self.log("STARTUP AUTOMATION - LEAD SCRAPING")
        self.log("="*60)
        
        if self.is_already_running_today():
            self.log("✓ Already ran today - skipping scraper")
            return True
        
        if not self.scraper_script.exists():
            self.log("✗ Scraper script not found: " + str(self.scraper_script))
            return False
        
        self.save_state("running_scraper")
        self.log(f"Starting scraper: {self.scraper_script.name}")
        
        try:
            # Run scraper with timeout of 2 hours
            result = subprocess.run(
                [sys.executable, str(self.scraper_script)],
                cwd=str(self.root_path),
                timeout=7200,  # 2 hours max
                capture_output=True,
                text=True
            )
            
            # Log output
            if result.stdout:
                self.log("Scraper output:")
                for line in result.stdout.split('\n')[-20:]:  # Last 20 lines
                    if line.strip():
                        self.log(f"  {line}")
            
            if result.returncode == 0:
                self.log("✓ Scraper completed successfully")
                return True
            else:
                self.log(f"✗ Scraper failed with code {result.returncode}")
                if result.stderr:
                    self.log(f"Error: {result.stderr[-500:]}")  # Last 500 chars
                return False
                
        except subprocess.TimeoutExpired:
            self.log("✗ Scraper timeout (>2 hours)")
            return False
        except Exception as e:
            self.log(f"✗ Scraper error: {e}")
            return False
    
    def send_summary(self):
        """Send daily summary email"""
        self.save_state("running_email")
        self.log("")
        self.log("="*60)
        self.log("SENDING SUMMARY EMAIL")
        self.log("="*60)
        
        if not self.email_script.exists():
            self.log("✗ Email script not found: " + str(self.email_script))
            return False
        
        self.log("Sending summary email...")
        
        try:
            result = subprocess.run(
                [sys.executable, str(self.email_script)],
                cwd=str(self.root_path),
                timeout=300,  # 5 minutes max
                capture_output=True,
                text=True
            )
            
            # Log output
            if result.stdout:
                for line in result.stdout.split('\n'):
                    if line.strip():
                        self.log(f"  {line}")
            
            if result.returncode == 0:
                self.log("✓ Email sent successfully")
                return True
            else:
                self.log(f"✗ Email sending failed with code {result.returncode}")
                return False
                
        except subprocess.TimeoutExpired:
            self.log("✗ Email timeout")
            return False
        except Exception as e:
            self.log(f"✗ Email error: {e}")
            return False
    
    def run(self):
        """Execute full startup automation"""
        print("\n")
        print("╔" + "="*58 + "╗")
        print("║" + " "*58 + "║")
        print("║" + "  STRUCTCREW STARTUP AUTOMATION".center(58) + "║")
        print("║" + " "*58 + "║")
        print("╚" + "="*58 + "╝")
        print("")
        
        self.log("Starting boot-time automation...")
        
        # Run scraper
        scraper_ok = self.run_scraper()
        
        if not scraper_ok:
            self.log("✗ Scraper failed - skipping email")
            self.save_state("failed")
            return 1
        
        # Wait a moment before sending email
        self.log("Waiting 10 seconds before sending email...")
        time.sleep(10)
        
        # Send email
        email_ok = self.send_summary()
        
        if email_ok:
            self.log("")
            self.log("="*60)
            self.log("✓ STARTUP AUTOMATION COMPLETE")
            self.log("="*60)
            self.save_state("completed")
            return 0
        else:
            self.log("⚠ Scraping completed but email failed")
            self.save_state("completed_no_email")
            return 1


if __name__ == "__main__":
    automation = StartupAutomation()
    sys.exit(automation.run())
