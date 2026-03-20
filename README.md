# Train Me - AI Behavioral Training Platform

Monorepo containing:
- `backend/`: FastAPI API service (auth, sessions, progress, admin)
- `web_app/`: Browser client app (all user/admin pages)
- `flutter_app/`: Flutter client app (paused)
- `database/`: SQL schema notes
- `infra/`: docker-compose for local deployment (optional)
- `docs/`: architecture and implementation notes

## Quick Start (Web, No Docker)
1. Start backend:
   - `cd backend`
   - `python -m venv .venv`
   - `.venv\\Scripts\\activate`
   - `python -m pip install -r requirements.txt`
   - `python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload`
2. Start web frontend:
   - `powershell -ExecutionPolicy Bypass -File .\\scripts\\run_web.ps1 -Port 5173`
3. Open:
   - `http://localhost:5173`

## Seeded Accounts
- `user@trainme.local` / `User123!`
- `admin@trainme.local` / `Admin123!`

## Core Features
- Authentication and profile creation
- Personalized daily scenario sessions
- Answer evaluation and psychological explanations
- Progress tracking and behavioral trait scoring
- Leaderboards and achievements
- Admin scenario/category management and analytics

## Production Deployment
You have two good options:

1. No VPS (simplest): Host `web_app` on Hostinger static hosting and deploy `backend` on a managed service (Railway/Render/Fly.io) with managed Postgres.
2. VPS (full control): Use `infra/docker-compose.yml` with Docker + Caddy + Postgres + Redis.

### VPS quick deploy
1. Point your domain DNS `A` record to the VPS IP.
2. Copy `infra/.env.example` to `infra/.env` and fill real values.
3. Set frontend API base in `web_app/config.js` (or keep empty if using same domain reverse proxy).
4. Run from `infra`:
   - `docker compose --env-file .env up -d --build`
5. Open `https://<your-domain>`.

### Important
- Rotate all secrets before production (`AUTH_SECRET_KEY`, `HF_API_KEY`).
- Do not commit real keys to git.
- Set `CORS_ORIGINS` to your real frontend domain(s) only.
