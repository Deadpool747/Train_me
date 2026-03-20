param(
  [int]$Port = 5173
)

$root = "C:\Users\Khanf\OneDrive\Documents\Train Me\web_app"
Set-Location $root

$venvPython = "C:\Users\Khanf\OneDrive\Documents\Train Me\backend\.venv311\Scripts\python.exe"

if (Test-Path $venvPython) {
  & $venvPython -m http.server $Port
} elseif (Get-Command py -ErrorAction SilentlyContinue) {
  py -m http.server $Port
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
  python -m http.server $Port
} else {
  Write-Error 'Python is not installed. Install Python to run local web server.'
}
