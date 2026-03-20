param(
  [Parameter(Mandatory = $true)]
  [string]$ApiHostIp,
  [string]$FlutterRoot = 'C:\src\flutter'
)

$ErrorActionPreference = 'Stop'

$flutterCmd = "$FlutterRoot\\bin\\flutter.bat"
if (-not (Test-Path $flutterCmd)) {
  $flutterCmd = 'flutter'
}

$baseUrl = "http://$ApiHostIp`:8000/api/v1"
Write-Host "Using API_BASE_URL=$baseUrl"

Set-Location "C:\Users\Khanf\OneDrive\Documents\Train Me\flutter_app"
& $flutterCmd pub get
& $flutterCmd run --dart-define "API_BASE_URL=$baseUrl"
