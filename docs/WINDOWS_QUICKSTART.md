# One-Command Windows Setup (No Docker)

## 1) Run as Administrator (PowerShell)
`Set-ExecutionPolicy Bypass -Scope Process -Force`
`cd "C:\Users\Khanf\OneDrive\Documents\Train Me"`
`powershell -ExecutionPolicy Bypass -File .\scripts\setup_flutter_windows.ps1`

## 2) Start backend (separate terminal)
`cd "C:\Users\Khanf\OneDrive\Documents\Train Me\backend"`
`py -m venv .venv`
`.venv\Scripts\activate`
`py -m pip install -r requirements.txt`
`copy .env.example .env`
`py -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload`

## 3) Run app on Android phone
`cd "C:\Users\Khanf\OneDrive\Documents\Train Me"`
`powershell -ExecutionPolicy Bypass -File .\scripts\run_android.ps1 -ApiHostIp 192.168.1.84`
