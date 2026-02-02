# Startup Automation Setup

Automatically scrape 200+ leads and send summary email whenever you turn on your laptop.

## Quick Setup (2 minutes)

### Step 1: Run Setup Script
1. Open File Explorer
2. Navigate to: `C:\Users\Asus\Desktop\StructCrew_LeadGen`
3. Right-click `setup_startup_task.bat`
4. Select **"Run as administrator"**
5. Wait for success message
6. Press any key to close

### Step 2: Restart Your Laptop
The task will run automatically on next boot.

---

## What Happens on Boot

```
Boot → Scraper starts → Scrapes 200+ leads → Email sent → Done
Timeline: ~30-60 minutes total
```

1. **When:** Immediately after Windows starts
2. **What:** Runs `startup_automation.py`
3. **Actions:**
   - Scrapes Instagram posts and extracts emails
   - Target: 200+ leads minimum
   - Sends summary email with results
   - Logs everything to `logs/startup_automation.log`

---

## Important Notes

⚠️ **Run as Administrator** - The .bat file MUST be run as administrator
- Scheduled tasks that run at system startup require admin privileges

✓ **Don't worry about timing** - Runs immediately when Windows starts, not at a fixed time

✓ **Safe to interrupt** - If you need to stop it, just kill the Python process

---

## View/Manage the Task

### See Task Status
Press `Win + R` and type:
```
taskschd.msc
```

Then find: **StructCrew-StartupAutomation**

### Disable Task (temporarily)
```
Right-click task → Disable
```

### Re-enable Task
```
Right-click task → Enable
```

### Delete Task (if needed)
```
Right-click task → Delete
```

Or from Command Prompt (as admin):
```
schtasks /delete /tn "StructCrew-StartupAutomation" /f
```

---

## Check Logs

After each boot, check results in:
- `logs/startup_automation.log` - Full automation log
- `logs/local_scraper.log` - Detailed scraper log

Example log output:
```
[2024-12-03 09:15:23] Starting boot-time automation...
[2024-12-03 09:15:24] Starting scraper: scraper_pro.py
[2024-12-03 09:52:34] ✓ Scraper completed successfully
[2024-12-03 09:52:34] Sending summary email...
[2024-12-03 09:52:42] ✓ Email sent successfully
```

---

## Troubleshooting

### Task Doesn't Run on Boot
**Solution 1:** Re-run setup script with admin privileges
```
Right-click setup_startup_task.bat → Run as administrator
```

**Solution 2:** Check if task exists
```
Windows Key + R → Type: cmd
schtasks /query /tn "StructCrew-StartupAutomation"
```

### "Python not found" error
Make sure virtual environment exists:
```
.venv/Scripts/python.exe
```

If missing, run:
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### Task runs but no leads scraped
1. Check Gmail credentials in `.env` file
2. Check Instagram username/password
3. Review logs: `logs/local_scraper.log`
4. Make sure you have Instagram browser extension or necessary tools

### Email not sent
1. Verify `.env` has:
   - `FROM_EMAIL` = your Gmail
   - `GMAIL_APP_PASSWORD` = app password (not regular password)
   - `TO_EMAIL` = recipient

See `GMAIL_SETUP.md` for email configuration

---

## Customization

### Change Target Lead Count
Edit `startup_automation.py`, find this line:
```python
# Run scraper with timeout of 2 hours
result = subprocess.run(
```

Change timeout or modify scraper parameters in `1_scraper/scraper_pro.py`

### Change When It Runs
To change from startup to a specific time:

1. Open Task Scheduler (`Win + R` → `taskschd.msc`)
2. Right-click task → Properties
3. Triggers tab → Edit → Change schedule type

Or delete and recreate with different trigger:
```
schtasks /delete /tn "StructCrew-StartupAutomation" /f
```

---

## Performance Notes

- **Scraping time:** 30-60 minutes for 200+ leads
- **CPU usage:** Medium (Playwright browser automation)
- **RAM usage:** 500-800 MB
- **Network:** Constant for 30-60 minutes

Your laptop can be used during scraping. It won't lock or freeze.

---

## Email Summary Contents

The email includes:
- ✓ Posts scraped
- ✓ Emails extracted
- ✓ Email success rates
- ✓ Bounce rate
- ✓ Open/reply rates
- ✓ Error count
- ✓ Session details

---

## Security Notes

✓ Task runs with SYSTEM privileges (secure)
✓ .env file with credentials is NOT shared
✓ Logs don't contain sensitive data
✓ GitHub sync only runs on your approval

---

## Next Steps

1. ✓ Run `setup_startup_task.bat` as admin
2. ✓ Restart your laptop
3. ✓ Check `logs/startup_automation.log` after boot
4. ✓ Verify email arrives in inbox
5. ✓ Celebrate! 🎉

---

**Questions?** Check your logs first - they contain detailed error messages.
