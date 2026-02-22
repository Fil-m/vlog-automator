# Check for Administrator privileges
$currentPrincipal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $currentPrincipal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Host "Requesting Administrator privileges..." -ForegroundColor Yellow
    Start-Process powershell -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`"" -Verb RunAs
    exit
}

Write-Host "Installing FFmpeg using winget..." -ForegroundColor Cyan
winget install "FFmpeg (Full)" --source winget --accept-package-agreements --accept-source-agreements

if ($LASTEXITCODE -eq 0) {
    Write-Host "`nFFmpeg installed successfully!" -ForegroundColor Green
    Write-Host "Please restart this terminal or your IDE for the PATH changes to take effect." -ForegroundColor Yellow
} else {
    Write-Host "`nInstallation failed. You might need to install it manually from ffmpeg.org." -ForegroundColor Red
}
pause
