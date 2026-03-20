# Backend Service

## Run locally
1. `python -m venv .venv311`
2. `.venv311\\Scripts\\activate`
3. `pip install -r requirements.txt`
4. `uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload`

## Seeded accounts
- User: `user@trainme.local` / `User123!`
- Admin: `admin@trainme.local` / `Admin123!`

## LLM mode (Hugging Face Inference API)
Configure in `.env`:
- `LLM_PROVIDER=huggingface`
- `HF_API_KEY=...`
- `HF_MODEL=Qwen/Qwen2.5-7B-Instruct`
- `HF_BASE_URL=https://router.huggingface.co/v1`
- `CORS_ORIGINS=https://your-frontend-domain.com`
- `AUTH_SECRET_KEY=<long-random-secret>`

Check `/health` for `llm_provider`, `llm_enabled`, and `hf_model`.

## Notes
- LLM calls use retry + backoff for transient errors.
- Response caching is enabled in-process to reduce repeated latency/cost.
- If HF fails, the app falls back to deterministic rule-based explanations.

## API Modules
- `POST /api/v1/auth/signup`
- `POST /api/v1/auth/login`
- `GET /api/v1/users/me`
- `GET/PUT /api/v1/users/me/profile`
- `GET /api/v1/scenarios/daily`
- `POST /api/v1/sessions/{session_id}/answers`
- `GET /api/v1/sessions/{session_id}/explanations/{scenario_id}`
- `GET /api/v1/progress/me`
- `GET /api/v1/progress/behavioral-scores/me`
- `GET /api/v1/progress/achievements/me`
- `GET /api/v1/progress/leaderboard`
- `GET /api/v1/admin/health`
- `POST /api/v1/admin/scenarios`
- `POST /api/v1/admin/scenarios/bulk-upload`
- `GET /api/v1/admin/analytics/overview`
