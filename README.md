# Krikbuzz Live

A mobile-first live cricket match centre with a FastAPI backend, React client, SQLite/PostgreSQL persistence, JWT auth, WebSockets, predictions, chat, and grounded match Q&A.

## Run locally

### Backend (Python 3.10+)
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\\Scripts\\Activate.ps1
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env  # Windows; on macOS/Linux use: cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

### Frontend (Node 18+)
In a second terminal:
```bash
cd frontend
npm install
copy .env.example .env
npm run dev
```
Open http://localhost:5173. API docs: http://localhost:8000/docs.

## Demo behavior
The backend creates an always-running `demo` match and stores a delivery every 3 seconds. The client receives balls over `/ws?matchId=demo&since=<seq>` and also loads replay through the balls endpoint.

## Test accounts
Create a fan account in the UI. To create an admin locally, sign up, then promote the user in SQLite:
```sql
UPDATE users SET role='admin' WHERE email='your-email@example.com';
```
Never expose this admin operation in a public client. Then log in again to receive an admin JWT.

## API contract
- `GET /api/health`
- `POST /api/auth/signup`, `POST /api/auth/login`
- `GET /api/matches`
- `GET /api/matches/{id}/balls?since=<seq>`
- WebSocket `/ws?matchId=<id>&since=<seq>`
- `POST /api/matches/{id}/predictions`
- `GET /api/matches/{id}/leaderboard`
- `POST /api/matches/{id}/chat`
- `POST /api/matches/{id}/ask`
- `POST /api/matches/{id}/simulate` (admin only)

## Important implementation notes
- Passwords are hashed; JWTs are validated server-side; fan/admin authorization is enforced on the simulator endpoint.
- Ball sequence numbers are monotonically increasing per match, persisted before broadcast.
- Reconnect replay queries all stored balls with `seq > since`, ordered by sequence.
- Ask-match responses are derived only from persisted deliveries and refuse unsupported questions.
- The chat moderation in this starter is a conservative local blocklist, **not semantic AI moderation**. Add an LLM moderation provider before claiming M5 fully complete.
- Commentary currently uses a deterministic data-only template. It is non-blocking and safe, but is **not LLM-generated**. Add a background task/provider to satisfy the full AI commentary requirement.
- For production multi-instance WebSockets, use Redis pub/sub; the in-memory hub here is single-instance.
- SQLite is for local development. Use managed PostgreSQL for deployment.
- Rate limiting is in-process; use Redis for production/multi-instance limits.
- Add automated tests and deployment environment variables before submission.

## Environment
Copy `.env.example` to `.env`. Never commit `.env`, API keys, JWT secrets, or production credentials.
