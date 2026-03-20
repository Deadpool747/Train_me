# Train Me Web App

Web client for:
- landing page
- signup/login
- dashboard
- daily scenario session
- explanation results
- progress analytics
- achievements
- leaderboards
- user profile
- admin dashboard
- scenario management
- analytics dashboard
- user management

## Run locally
1. Start backend first (from `backend`):
   - `py -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload`
2. Start web server:
   - `powershell -ExecutionPolicy Bypass -File ..\\scripts\\run_web.ps1 -Port 5173`
3. Open browser:
   - `http://localhost:5173`

## Production API base
- Edit `web_app/config.js`:
  - `apiBase: "https://api.yourdomain.com/api/v1"` (if backend is on another domain)
- If frontend and backend are behind same domain reverse proxy, leave it empty and it auto-uses `https://<domain>/api/v1`.

## Seeded login
- User: `user@trainme.local` / `User123!`
- Admin: `admin@trainme.local` / `Admin123!`
