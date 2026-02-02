param(
    [string]$TaskName = "StructCrew Home Scraper",
    [string]$StartTime = "09:00",
    [int]$RepeatHours = 4,
    [string]$PythonPath = "",
    [string]$ScriptPath = "",
    [string]$WorkingDir = "",
    [switch]$AddEmailTask = $false,
    [string]$EmailTaskName = "StructCrew Daily Email",
    [string]$EmailTime = "21:00",
    [string]$EmailScript = "4_email_sender\send_campaign_pro.py"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repo = (Get-Item $PSScriptRoot).Parent.FullName
if (-not $WorkingDir -or $WorkingDir.Trim() -eq "") { $WorkingDir = $repo }
if (-not $ScriptPath -or $ScriptPath.Trim() -eq "") { $ScriptPath = Join-Path $repo "home_scraper_runner.py" }

function Get-Python {
    param([string]$Preferred)
    if ($Preferred -and (Test-Path $Preferred)) { return $Preferred }
    $venv = Join-Path $repo "venv\Scripts\python.exe"
    if (Test-Path $venv) { return $venv }
    $py = Get-Command py -ErrorAction SilentlyContinue
    if ($py) { return $py.Source }
    $pyth = Get-Command python -ErrorAction SilentlyContinue
    if ($pyth) { return $pyth.Source }
    throw "Python executable not found"
}

$pythonExe = Get-Python -Preferred $PythonPath

if (-not (Test-Path $ScriptPath)) { throw "Script not found: $ScriptPath" }

$time = [DateTime]::ParseExact($StartTime, "HH:mm", $null)
$start = Get-Date -Hour $time.Hour -Minute $time.Minute -Second 0

try {
    if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
    }

    if ((Split-Path $pythonExe -Leaf).ToLower() -eq "py.exe") {
        $action = New-ScheduledTaskAction -Execute $pythonExe -Argument "-3 `"$ScriptPath`"" -WorkingDirectory $WorkingDir
    } else {
        $action = New-ScheduledTaskAction -Execute $pythonExe -Argument "`"$ScriptPath`"" -WorkingDirectory $WorkingDir
    }

    $trigger = New-ScheduledTaskTrigger -Daily -At $start -RepetitionInterval (New-TimeSpan -Hours $RepeatHours)
    $principal = New-ScheduledTaskPrincipal -LogonType Interactive -RunLevel Highest
    Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Principal $principal | Out-Null
} catch {
    $ri = ($RepeatHours * 60)
    if ((Split-Path $pythonExe -Leaf).ToLower() -eq "py.exe") {
        $tr = '"' + $pythonExe + '" -3 ' + '"' + $ScriptPath + '"'
    } else {
        $tr = '"' + $pythonExe + '" ' + '"' + $ScriptPath + '"'
    }
    if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
    }
    $null = schtasks /Create /F /TN $TaskName /TR $tr /SC DAILY /ST $StartTime /RI $ri /DU 24:00 /RL HIGHEST /IT
}

Write-Output "Created scheduled task: $TaskName"

if ($AddEmailTask) {
    try {
        if (Get-ScheduledTask -TaskName $EmailTaskName -ErrorAction SilentlyContinue) {
            Unregister-ScheduledTask -TaskName $EmailTaskName -Confirm:$false
        }
        $emailScriptPath = if ($EmailScript -match ":\\") { $EmailScript } else { Join-Path $repo $EmailScript }
        if ((Split-Path $pythonExe -Leaf).ToLower() -eq "py.exe") {
            $emailAction = New-ScheduledTaskAction -Execute $pythonExe -Argument "-3 `"$emailScriptPath`"" -WorkingDirectory $WorkingDir
        } else {
            $emailAction = New-ScheduledTaskAction -Execute $pythonExe -Argument "`"$emailScriptPath`"" -WorkingDirectory $WorkingDir
        }
        $et = [DateTime]::ParseExact($EmailTime, "HH:mm", $null)
        $emailStart = Get-Date -Hour $et.Hour -Minute $et.Minute -Second 0
        $emailTrigger = New-ScheduledTaskTrigger -Daily -At $emailStart
        $emailPrincipal = New-ScheduledTaskPrincipal -LogonType Interactive -RunLevel Highest
        Register-ScheduledTask -TaskName $EmailTaskName -Action $emailAction -Trigger $emailTrigger -Principal $emailPrincipal | Out-Null
        Write-Output "Created scheduled task: $EmailTaskName"
    } catch {
        $emailScriptPath = if ($EmailScript -match ":\\") { $EmailScript } else { Join-Path $repo $EmailScript }
        if ((Split-Path $pythonExe -Leaf).ToLower() -eq "py.exe") {
            $trEmail = '"' + $pythonExe + '" -3 ' + '"' + $emailScriptPath + '"'
        } else {
            $trEmail = '"' + $pythonExe + '" ' + '"' + $emailScriptPath + '"'
        }
        if (Get-ScheduledTask -TaskName $EmailTaskName -ErrorAction SilentlyContinue) {
            Unregister-ScheduledTask -TaskName $EmailTaskName -Confirm:$false
        }
        $null = schtasks /Create /F /TN $EmailTaskName /TR $trEmail /SC DAILY /ST $EmailTime /RL HIGHEST /IT
        Write-Output "Created scheduled task: $EmailTaskName"
    }
}
