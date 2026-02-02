@echo off
REM Windows Task Scheduler Setup for Boot-time Automation
REM This script creates a scheduled task that runs at startup

setlocal enabledelayexpand

REM Get the directory where this script is located
for /f "delims=" %%i in ('cd') do set CURRENT_DIR=%%i

echo.
echo =========================================================================
echo  STRUCTCREW STARTUP AUTOMATION - WINDOWS TASK SCHEDULER SETUP
echo =========================================================================
echo.
echo This will create a Windows Task that runs on system boot.
echo.

REM Check if running as admin
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo ERROR: This script must run as Administrator
    echo.
    echo How to run as Administrator:
    echo 1. Right-click this .bat file
    echo 2. Select "Run as administrator"
    echo.
    pause
    exit /b 1
)

echo [OK] Running as Administrator
echo.

REM Get Python path from virtual environment
set PYTHON_PATH=%CURRENT_DIR%\.venv\Scripts\python.exe

if not exist "%PYTHON_PATH%" (
    echo ERROR: Python not found in virtual environment
    echo Expected path: %PYTHON_PATH%
    echo.
    echo Please run: auto_setup.py or setup.py first to create .venv
    pause
    exit /b 1
)

echo [OK] Found Python: %PYTHON_PATH%
echo.

REM Get full path to startup script
set STARTUP_SCRIPT=%CURRENT_DIR%\startup_automation.py

if not exist "%STARTUP_SCRIPT%" (
    echo ERROR: startup_automation.py not found
    echo Expected path: %STARTUP_SCRIPT%
    pause
    exit /b 1
)

echo [OK] Found startup script: %STARTUP_SCRIPT%
echo.

REM Create the scheduled task
echo Creating Windows Task Scheduler job...
echo.

schtasks /create /tn "StructCrew-StartupAutomation" /tr "\"%PYTHON_PATH%\" \"%STARTUP_SCRIPT%\"" /sc onstart /ru SYSTEM /f /rl HIGHEST

if %errorLevel% equ 0 (
    echo.
    echo =========================================================================
    echo  SUCCESS! Task created successfully
    echo =========================================================================
    echo.
    echo Task Details:
    echo  - Name: StructCrew-StartupAutomation
    echo  - Trigger: At system startup
    echo  - Run with: System privileges (HIGHEST)
    echo.
    echo What happens next:
    echo  1. Every time your laptop boots, this task will run
    echo  2. It will automatically scrape 200+ leads from Instagram
    echo  3. After scraping, it sends a summary email with results
    echo.
    echo LOGS:
    echo  - Scraper logs: %CURRENT_DIR%\logs\local_scraper.log
    echo  - Automation logs: %CURRENT_DIR%\logs\startup_automation.log
    echo.
    echo MANAGEMENT:
    echo  - To view tasks: Open Task Scheduler (press Win+R, type: taskschd.msc)
    echo  - To modify: Right-click task ^> Properties
    echo  - To disable: Right-click task ^> Disable
    echo  - To delete: Right-click task ^> Delete
    echo.
    echo =========================================================================
    echo.
    pause
    exit /b 0
) else (
    echo.
    echo ERROR: Failed to create task (error code %errorLevel%)
    echo.
    echo Troubleshooting:
    echo  1. Make sure you're running as Administrator
    echo  2. Check if task already exists:
    echo     schtasks /query /tn "StructCrew-StartupAutomation"
    echo.
    echo  3. To delete existing task:
    echo     schtasks /delete /tn "StructCrew-StartupAutomation" /f
    echo.
    pause
    exit /b 1
)
