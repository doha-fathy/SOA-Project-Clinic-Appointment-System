# powershell -ExecutionPolicy Bypass -File .\run_all.ps1
# run this in terminal from path medibook-19
param([switch]$Stop)

$root   = "D:\Year 4 - Sem 1\SOA\Group Assignment\SOA-Project-Clinic-Appointment-System"
$python = "$root\.venv\Scripts\python.exe"
$svc = "$root\medibook-19\services"

$services = [ordered]@{
  appointment  = "$svc\appointment"
  doctor       = "$svc\doctor"
  billing      = "$svc\Billing"
  patient      = "$svc\patient"
  notification = "$svc\notification"
}
$pidFile = "$PSScriptRoot\services.pids"

# stop anything this script started before
if (Test-Path $pidFile) {
  Get-Content $pidFile | ForEach-Object { taskkill /PID $_ /T /F 2>$null | Out-Null }
  Remove-Item $pidFile
  Write-Host "stopped old services"
}
if ($Stop) { return }

foreach ($name in $services.Keys) {
  $p = Start-Process -FilePath $python -ArgumentList "app.py" `
        -WorkingDirectory $services[$name] -PassThru -WindowStyle Minimized
  $p.Id | Add-Content $pidFile
  Write-Host "started $name (PID $($p.Id))"
}