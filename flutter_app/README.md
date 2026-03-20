# Flutter App

This app includes:
- onboarding/profile form
- daily scenario challenge flow
- response submission with feedback
- progress dashboard and achievements

## Run (Android phone)
1. Ensure Flutter SDK is installed and on PATH.
2. Ensure backend is running on your laptop (`infra/docker-compose.yml`).
3. Find your laptop local IPv4 (example `192.168.1.25`).
4. Run:
   - `powershell -ExecutionPolicy Bypass -File ..\\scripts\\run_android.ps1 -ApiHostIp 192.168.1.25`

Alternative direct command:
- `flutter run --dart-define API_BASE_URL=http://192.168.1.25:8000/api/v1`

## Notes
- For Android emulator use default `http://10.0.2.2:8000/api/v1`.
- For physical phone use your laptop IP and same Wi-Fi network.
