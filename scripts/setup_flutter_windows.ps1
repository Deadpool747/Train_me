param(
  [string]$FlutterRoot = 'C:\src\flutter'
)

$ErrorActionPreference = 'Stop'

Write-Host 'Checking winget...'
if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
  throw 'winget is not available. Install App Installer from Microsoft Store first.'
}

Write-Host 'Installing Flutter via winget...'
winget install -e --id Flutter.Flutter --accept-package-agreements --accept-source-agreements

if (-not (Test-Path "$FlutterRoot\\bin\\flutter.bat")) {
  Write-Host 'Flutter not found at expected path. Searching common install paths...'
  $candidate = Get-ChildItem -Path "$env:LOCALAPPDATA\\Programs","C:\src","C:\tools" -Recurse -Filter flutter.bat -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($candidate) {
    $FlutterRoot = Split-Path (Split-Path $candidate.FullName -Parent) -Parent
  }
}

if (-not (Test-Path "$FlutterRoot\\bin\\flutter.bat")) {
  throw 'Flutter install completed but flutter.bat was not found. Please install manually from docs.flutter.dev.'
}

Write-Host "Using Flutter root: $FlutterRoot"

$userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
if ($userPath -notlike "*$FlutterRoot\\bin*") {
  [Environment]::SetEnvironmentVariable('Path', "$userPath;$FlutterRoot\\bin", 'User')
  Write-Host 'Added Flutter to User PATH. Open a NEW terminal for PATH to apply.'
}

$env:Path = "$env:Path;$FlutterRoot\\bin"

Write-Host 'Running flutter --version'
& "$FlutterRoot\\bin\\flutter.bat" --version

Write-Host 'Running flutter doctor'
& "$FlutterRoot\\bin\\flutter.bat" doctor

Write-Host 'Flutter setup complete.'
