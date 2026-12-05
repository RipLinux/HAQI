# Local setup

Install Python 3.11+, uv, Node 24, npm, Docker Desktop, and Git. Copy
`.env.example` to `.env` and replace the local database password placeholder.
For the local stack, run `docker compose up --build` from the repository root.
Compose waits for PostgreSQL, runs `alembic upgrade head`, then starts the API.
The API health endpoint is
`http://localhost:8000/api/v1/health`, the frontend is
`http://localhost:5173`, and MLflow is `http://localhost:5000`.

## Run the RAG-backed API locally

From the repository root:

```bash
uv sync --project backend --extra dev
uv run --project backend alembic -c backend/alembic.ini upgrade head
uv run --project backend uvicorn main:app --app-dir backend --reload --port 8000
```

This starts `backend/main.py`, which serves the active `/api/v1/chat` RAG flow.
The separate `app.main:app` entry point is a smaller modular API surface. Both
entry points use the same synchronous SQLAlchemy engine, Alembic schema, and
cookie-backed anonymous identity dependencies.

The default `.env.example` uses PostgreSQL with pgvector. Production must use a
PostgreSQL URL, set `ENVIRONMENT=production`, set
`ANONYMOUS_COOKIE_SECURE=true`, and configure `CORS_ORIGINS` with the exact
HTTPS frontend origins. Startup rejects SQLite and insecure production
identity cookies. SQLite is supported only when explicitly selected for
development or tests; never point tests at `backend/haqi_local.db`.

Alembic is the only supported schema migration mechanism. Run
`uv run alembic upgrade head` before starting a local API against a fresh or
existing database. The initial migration preserves the existing application
tables and rows when adopting an unversioned schema. It does not import or
verify official source data.

LLM generation is disabled by default. To enable OpenAI, explicitly set
`HAQI_LLM_PROVIDER=openai`, choose `HAQI_LLM_MODEL`, and provide
`OPENAI_API_KEY` through the process environment or deployment secret store.
No model is selected by default. Configure `HAQI_LLM_TIMEOUT_SECONDS` and
`HAQI_LLM_MAX_OUTPUT_TOKENS` as needed. Provider failures or rejected
citations preserve the deterministic answer. Compose forwards these
environment variables; do not commit credentials.

For frontend development, start the API above and run `cd frontend`, `npm ci`,
and `npm run dev` in a second terminal. Vite proxies `/api/v1` to
`http://127.0.0.1:8000` locally and to `http://backend:8000` in Compose.
For a static production deployment, route `/api/v1` to the backend on the
same origin or set `VITE_API_URL` to the public API base URL before building.
If containers fail, inspect `docker compose logs <service>` and verify ports
5432, 5000, 5173, and 8000 are available.

## Deploy the frontend to Vercel

1. Import the HAQI GitHub repository into Vercel. Set **Root Directory** to
   `frontend` and select Node.js **24.x** in the project settings.
   `frontend/vercel.json` configures Vite, `npm ci`, `npm run build`, and
   `dist`. Its rewrite lets React Router handle direct links and reloads.
2. Deploy the FastAPI entry point `backend/main.py` on a host that can serve
   its API over HTTPS. Open `https://<backend-host>/api/v1/health` and confirm
   it returns JSON before connecting the frontend.
3. In Vercel, set `VITE_API_URL` to `https://<backend-host>/api/v1` for the
   Preview environment. Set it separately for Production when ready. This
   variable goes into the browser bundle and should contain only the public
   API base URL. Redeploy after changing it. If the API host restricts CORS,
   allow requests from the Vercel deployment origin.
4. Deploy the branch as a Preview. Open `/services/national-id` directly and
   reload it. Check the sources page, submit a document readiness check, and
   send a question to the assistant. Verify they use the HTTPS backend in
   the browser's Network panel before promoting the deployment.
