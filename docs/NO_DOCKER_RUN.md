# No-Docker Run Guide (Windows + Android)

## 1) Backend without Docker
Open Command Prompt in `C:\Users\Khanf\OneDrive\Documents\Train Me\backend`

Use whichever Python launcher works:

Option A:
`py -m venv .venv`
`.
venv\Scripts\activate`
`py -m pip install -r requirements.txt`
`copy .env.example .env`
`py -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload`

Option B (if `python` command works):
`python -m venv .venv`
`.venv\Scripts\activate`
`python -m pip install -r requirements.txt`
`copy .env.example .env`
`python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload`

## 2) Run Flutter on Android phone
1. Find laptop IP: `ipconfig`
2. Run app from `flutter_app` with your IP:
`flutter pub get`
`flutter run --dart-define API_BASE_URL=http://YOUR_LAPTOP_IP:8000/api/v1`

## 3) Network notes
- Phone and laptop must be on same Wi-Fi.
- Allow Python through Windows Firewall when prompted.
- If Android cleartext warning appears, set `usesCleartextTraffic=true` in AndroidManifest once the `android/` folder exists.

