#!/usr/bin/env bash
set -euo pipefail

TASK_NAME="StructCrew Home Scraper"
START_INTERVAL=$((4*3600))
EMAIL_TASK_NAME="StructCrew Daily Email"
EMAIL_TIME="09:00"

REPO_DIR="$(cd "$(dirname "$0")"/.. && pwd)"
PYTHON_BIN="${REPO_DIR}/venv/bin/python"
[[ -x "$PYTHON_BIN" ]] || PYTHON_BIN="python3"

SCRAPER_SCRIPT="${REPO_DIR}/home_scraper_runner.py"
EMAIL_SCRIPT="${REPO_DIR}/4_email_sender/send_campaign_pro.py"

LAUNCH_AGENTS_DIR="$HOME/Library/LaunchAgents"
mkdir -p "$LAUNCH_AGENTS_DIR"

SCRAPER_PLIST="$LAUNCH_AGENTS_DIR/com.structcrew.leadgen.scraper.plist"
EMAIL_PLIST="$LAUNCH_AGENTS_DIR/com.structcrew.leadgen.email.plist"

cat > "$SCRAPER_PLIST" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple Computer//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>com.structcrew.leadgen.scraper</string>
  <key>ProgramArguments</key>
  <array>
    <string>$PYTHON_BIN</string>
    <string>$SCRAPER_SCRIPT</string>
  </array>
  <key>WorkingDirectory</key><string>$REPO_DIR</string>
  <key>RunAtLoad</key><true/>
  <key>StartInterval</key><integer>$START_INTERVAL</integer>
  <key>StandardOutPath</key><string>$REPO_DIR/logs/launchd_scraper.out</string>
  <key>StandardErrorPath</key><string>$REPO_DIR/logs/launchd_scraper.err</string>
</dict>
</plist>
PLIST

HOUR="${EMAIL_TIME%%:*}"
MINUTE="${EMAIL_TIME##*:}"
cat > "$EMAIL_PLIST" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple Computer//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>com.structcrew.leadgen.email</string>
  <key>ProgramArguments</key>
  <array>
    <string>$PYTHON_BIN</string>
    <string>$EMAIL_SCRIPT</string>
  </array>
  <key>WorkingDirectory</key><string>$REPO_DIR</string>
  <key>RunAtLoad</key><true/>
  <key>StartCalendarInterval</key>
  <dict>
    <key>Hour</key><integer>$HOUR</integer>
    <key>Minute</key><integer>$MINUTE</integer>
  </dict>
  <key>StandardOutPath</key><string>$REPO_DIR/logs/launchd_email.out</string>
  <key>StandardErrorPath</key><string>$REPO_DIR/logs/launchd_email.err</string>
</dict>
</plist>
PLIST

launchctl unload "$SCRAPER_PLIST" >/dev/null 2>&1 || true
launchctl unload "$EMAIL_PLIST" >/dev/null 2>&1 || true
launchctl load "$SCRAPER_PLIST"
launchctl load "$EMAIL_PLIST"
echo "Installed launchd jobs: $SCRAPER_PLIST and $EMAIL_PLIST"
