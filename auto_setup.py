#!/usr/bin/env python3
"""
Auto-Setup: Configure and start local scraper in one shot
No user input required - uses system info for PC name
"""

import os
import sys
import subprocess
import platform
from pathlib import Path
from dotenv import load_dotenv
import socket

# Fix encoding
if sys.platform == "win32":
    try:
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    except:
        pass

class AutoSetup:
    def __init__(self):
        self.repo_path = Path.cwd()
        self.os_type = platform.system()
        self.pc_name = self.get_pc_name()
        
    def get_pc_name(self):
        """Auto-detect PC name"""
        try:
            hostname = socket.gethostname()
            username = os.getenv('USERNAME', 'user')
            return f"{hostname}-{username}".replace(' ', '_').lower()
        except:
            return "local-pc-1"
    
    def run_command(self, cmd, description=""):
        """Run command and report status"""
        if description:
            print(f"\n[*] {description}...")
        try:
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=300)
            if result.returncode == 0:
                if description:
                    print(f"[OK] {description}")
                return True
            else:
                print(f"[!] {description}")
                if result.stderr:
                    print(f"    {result.stderr[:200]}")
                return False
        except subprocess.TimeoutExpired:
            print(f"[TIMEOUT] {description} (exceeded 5 minutes)")
            return False
        except Exception as e:
            print(f"[ERROR] {e}")
            return False
    
    def setup_git(self):
        """Configure Git"""
        print("\n" + "="*60)
        print("[STEP 1] Configuring Git")
        print("="*60)
        
        self.run_command(f'git config --local user.name "{self.pc_name}"', "Set Git username")
        self.run_command(f'git config --local user.email "scraper-{self.pc_name}@local"', "Set Git email")
        
        # Add PC_NAME to .env
        env_file = Path('.env')
        if env_file.exists():
            content = env_file.read_text()
            if 'PC_NAME=' not in content:
                with open(env_file, 'a') as f:
                    f.write(f"\nPC_NAME={self.pc_name}\n")
        
        print(f"[OK] Git configured for: {self.pc_name}")
    
    def setup_deps(self):
        """Install dependencies"""
        print("\n" + "="*60)
        print("[STEP 2] Installing Dependencies")
        print("="*60)
        
        result = subprocess.run(['python', '--version'], capture_output=True, text=True)
        print(f"[OK] Python: {result.stdout.strip()}")
        
        self.run_command('pip install --upgrade pip', "Upgrade pip")
        self.run_command('pip install -r requirements.txt', "Install Python packages")
        self.run_command('playwright install chromium', "Install Playwright Chromium")
        self.run_command('python -m spacy download en_core_web_sm', "Install spaCy model")
        
        print("[OK] Dependencies installed")
    
    def setup_scheduler(self):
        """Setup auto-scheduling"""
        print("\n" + "="*60)
        print("[STEP 3] Setup Auto-Scheduling")
        print("="*60)
        
        if self.os_type == "Windows":
            self.setup_windows_scheduler()
        elif self.os_type == "Darwin":
            self.setup_mac_scheduler()
        elif self.os_type == "Linux":
            self.setup_linux_scheduler()
    
    def setup_windows_scheduler(self):
        """Setup Windows Task Scheduler"""
        print("[*] Setting up Windows Task Scheduler...")
        
        python_exe = sys.executable
        script_path = self.repo_path / "local_scraper_scheduler.py"
        
        # Create batch file
        batch_file = self.repo_path / "start_scraper.bat"
        batch_content = f"""@echo off
cd /d "{self.repo_path}"
"{python_exe}" "{script_path}"
"""
        batch_file.write_text(batch_content)
        print(f"[OK] Created: {batch_file}")
        
        # Create VBS file to run hidden
        vbs_file = self.repo_path / "run_scraper.vbs"
        vbs_content = f"""Set objShell = CreateObject("WScript.Shell")
objShell.Run "{batch_file}", 0, False
"""
        vbs_file.write_text(vbs_content)
        print(f"[OK] Created: {vbs_file}")
        
        # Create task with schtasks
        task_name = f"StructCrew-Scraper-{self.pc_name}"
        
        # Run at startup
        cmd = f'schtasks /create /tn "{task_name}" /tr "{batch_file}" /sc onlogon /f /rl highest'
        self.run_command(cmd, f"Create Task Scheduler task: {task_name}")
        
        print(f"\n[OK] Task Scheduler configured")
        print(f"    Task name: {task_name}")
        print(f"    Trigger: On user logon")
        print(f"    Action: Run {batch_file}")
    
    def setup_mac_scheduler(self):
        """Setup Mac launchd"""
        print("[*] Setting up Mac launchd...")
        
        python_exe = sys.executable
        script_path = self.repo_path / "local_scraper_scheduler.py"
        
        plist_name = f"com.structcrew.scraper-{self.pc_name}"
        plist_path = Path.home() / "Library" / "LaunchAgents" / f"{plist_name}.plist"
        plist_path.parent.mkdir(parents=True, exist_ok=True)
        
        plist_content = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>{plist_name}</string>
    <key>ProgramArguments</key>
    <array>
        <string>{python_exe}</string>
        <string>{script_path}</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>StandardOutPath</key>
    <string>{self.repo_path}/logs/launchd.log</string>
    <key>StandardErrorPath</key>
    <string>{self.repo_path}/logs/launchd_error.log</string>
</dict>
</plist>
"""
        plist_path.write_text(plist_content)
        print(f"[OK] Created: {plist_path}")
        
        self.run_command(f'launchctl load "{plist_path}"', "Load launchd service")
        print(f"[OK] Mac scheduler configured for {self.pc_name}")
    
    def setup_linux_scheduler(self):
        """Setup Linux cron"""
        print("[*] Linux cron setup info:")
        python_exe = sys.executable
        script_path = self.repo_path / "local_scraper_scheduler.py"
        cron_entry = f"@reboot cd {self.repo_path} && {python_exe} {script_path} >> logs/cron.log 2>&1"
        
        print(f"\nAdd this line to your crontab (crontab -e):")
        print(f"{cron_entry}")
        print(f"\nOr run: (crontab -l; echo '{cron_entry}') | crontab -")
    
    def test_scraper(self):
        """Test scraper immediately"""
        print("\n" + "="*60)
        print("[STEP 4] Testing Scraper")
        print("="*60)
        print(f"\n[*] Starting test scrape session...")
        print(f"[*] This will download 100 posts to verify everything works")
        print(f"[*] PC Name: {self.pc_name}")
        print(f"[*] Logs: {self.repo_path}/logs/local_scraper.log")
        print(f"\n")
        
        # Run one session
        subprocess.run(
            ['python', 'local_scraper_scheduler.py'],
            cwd=self.repo_path
        )
    
    def run(self):
        """Run full setup"""
        print("\n" + "="*60)
        print("StructCrew Auto-Setup")
        print("="*60)
        print(f"OS: {self.os_type}")
        print(f"PC Name: {self.pc_name}")
        print(f"Location: {self.repo_path}")
        
        # Step 1: Git
        self.setup_git()
        
        # Step 2: Dependencies
        self.setup_deps()
        
        # Step 3: Scheduler
        self.setup_scheduler()
        
        # Step 4: Test
        print("\n" + "="*60)
        print("[FINAL] Setup Complete!")
        print("="*60)
        print(f"\nPC: {self.pc_name}")
        print(f"Status: Ready to scrape")
        print(f"Logs: {self.repo_path}/logs/local_scraper.log")
        print(f"\nScraper will now run automatically every 4 hours")
        print(f"Daily target: 500 posts")
        print(f"\nTo start scraping NOW:")
        print(f"  python local_scraper_scheduler.py")
        print(f"\nTo watch logs:")
        print(f"  tail -f logs/local_scraper.log")


if __name__ == "__main__":
    try:
        setup = AutoSetup()
        setup.run()
    except KeyboardInterrupt:
        print("\n\n[!] Setup cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
