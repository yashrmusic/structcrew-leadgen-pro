#!/usr/bin/env python3
"""
Setup Windows Task Scheduler to run daily workflow automatically
"""

import os
import sys
import subprocess
from pathlib import Path

def create_scheduled_task():
    """Create Windows scheduled task"""
    
    # Get paths
    script_dir = Path(__file__).parent
    workflow_script = script_dir / "run_complete_workflow.py"
    python_exe = sys.executable
    
    # Task name
    task_name = "StructCrew_DailyWorkflow"
    
    # PowerShell command to create task
    ps_command = f'''
$TaskName = "{task_name}"
$TaskAction = New-ScheduledTaskAction -Execute "{python_exe}" -Argument '"{workflow_script}"' -WorkingDirectory "{script_dir}"
$TaskTrigger = New-ScheduledTaskTrigger -Daily -At 09:00AM
$TaskSettings = New-ScheduledTaskSettingsSet -RunOnlyIfNetworkAvailable -StartWhenAvailable

Register-ScheduledTask -TaskName $TaskName -Action $TaskAction -Trigger $TaskTrigger -Settings $TaskSettings -Force

Write-Host "Task '$TaskName' created successfully"
Write-Host "Scheduled to run daily at 9:00 AM"
Write-Host "Script: {workflow_script}"
'''
    
    print("="*60)
    print("Windows Task Scheduler Setup")
    print("="*60)
    print()
    print("This will create a daily scheduled task that runs:")
    print(f"  Script: {workflow_script}")
    print(f"  Time: 9:00 AM (every day)")
    print(f"  Task: StructCrew_DailyWorkflow")
    print()
    
    try:
        # Run PowerShell command
        result = subprocess.run(
            ["powershell", "-Command", ps_command],
            capture_output=True,
            text=True
        )
        
        print(result.stdout)
        if result.stderr:
            print("STDERR:", result.stderr)
        
        if result.returncode == 0:
            print("\n[OK] Task scheduler setup complete!")
            return True
        else:
            print(f"\n[ERROR] Failed to create task (exit code: {result.returncode})")
            return False
            
    except Exception as e:
        print(f"[ERROR] {e}")
        return False

def create_batch_file():
    """Create batch file for manual running"""
    batch_file = Path(__file__).parent / "run_workflow.bat"
    
    content = f'''@echo off
cd /d {Path(__file__).parent}
python run_complete_workflow.py
pause
'''
    
    with open(batch_file, 'w') as f:
        f.write(content)
    
    print(f"[OK] Created batch file: {batch_file}")
    print("    (You can double-click to run manually)")
    return batch_file

def create_vbs_scheduler():
    """Create VBS script for silent scheduling"""
    vbs_file = Path(__file__).parent / "schedule_daily.vbs"
    
    content = f'''Set objFSO = CreateObject("Scripting.FileSystemObject")
Set objWshShell = WScript.CreateObject("WScript.Shell")

strScriptDir = "{Path(__file__).parent}"
strPythonScript = strScriptDir & "\\run_complete_workflow.py"
strPythonExe = "{sys.executable}"

' Create scheduled task using schtasks
strCommand = "schtasks /create /tn ""StructCrew_DailyWorkflow"" /tr """ & strPythonExe & " " & strPythonScript & """ /sc daily /st 09:00 /f"

objWshShell.Run strCommand, 0, True

WScript.Echo "Task scheduled successfully!"
WScript.Echo "Run time: 9:00 AM daily"
'''
    
    with open(vbs_file, 'w') as f:
        f.write(content)
    
    print(f"[OK] Created VBS scheduler: {vbs_file}")
    return vbs_file

def main():
    print("\n[SETUP] Daily Workflow Scheduler\n")
    
    # Try PowerShell method first
    print("[METHOD 1] Using PowerShell (Administrator required)...\n")
    if create_scheduled_task():
        print("\nScheduler setup complete!")
        create_batch_file()
        return 0
    
    # Fallback to batch file
    print("\n[METHOD 2] Creating manual run files...\n")
    create_batch_file()
    create_vbs_scheduler()
    
    print("\nFallback setup complete!")
    print("\nOptions to run daily:")
    print("1. Double-click 'run_workflow.bat' (manual)")
    print("2. Run 'schedule_daily.vbs' (requires admin)")
    print("3. Setup Windows Task Scheduler manually")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
