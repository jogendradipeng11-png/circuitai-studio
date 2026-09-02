$root = Split-Path -Parent $PSScriptRoot
Start-Process powershell -ArgumentList "-NoExit","-ExecutionPolicy","Bypass","-File",(Join-Path $root 'backend\run.ps1')
Start-Process powershell -ArgumentList "-NoExit","-ExecutionPolicy","Bypass","-File",(Join-Path $root 'frontend\run.ps1')
Start-Sleep -Seconds 3
Start-Process 'http://127.0.0.1:5173'
