$ErrorActionPreference = "Stop"

$backendDirectory = Split-Path -Parent $PSScriptRoot
$python = Join-Path $backendDirectory ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    throw "Crie o ambiente .venv do backend antes de instalar a tarefa."
}

$instanceDirectory = Join-Path $backendDirectory "instance"
New-Item -ItemType Directory -Path $instanceDirectory -Force | Out-Null
$serviceAccount = "$env:USERDOMAIN\$env:USERNAME"
$grant = "${serviceAccount}:(OI)(CI)F"
& icacls.exe $instanceDirectory /inheritance:r /grant:r $grant /T /C | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw "Não foi possível restringir as permissões do diretório instance."
}

$action = New-ScheduledTaskAction `
    -Execute $python `
    -Argument "-m flask --app run.py db-backup" `
    -WorkingDirectory $backendDirectory
$trigger = New-ScheduledTaskTrigger -Daily -At "2:00 AM"
$principal = New-ScheduledTaskPrincipal `
    -UserId "$env:USERDOMAIN\$env:USERNAME" `
    -LogonType S4U `
    -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable

Register-ScheduledTask `
    -TaskName "ValoraSQLiteBackup" `
    -Description "Cria e valida o backup diário do SQLite do Valora." `
    -Action $action `
    -Trigger $trigger `
    -Principal $principal `
    -Settings $settings `
    -Force | Out-Null

Write-Output "Tarefa diária ValoraSQLiteBackup instalada para 02:00."
