# Local setup

Install Python 3.11+, uv, Node 24, npm, Docker Desktop, and Git. Copy
`.env.example` to `.env`. For the local stack, run `docker compose up --build`
from the repository root. The API health endpoint is
`http://localhost:8000/api/v1/health`, the frontend is
`http://localhost:5173`, and MLflow is `http://localhost:5000`.

## Run the RAG-backed API locally

From the repository root:

```bash
cd backend
uv sync --extra dev
uv run uvicorn main:app --reload --port 8000
```

This starts `backend/main.py`, which serves the active `/api/v1/chat` RAG flow.
The separate `app.main:app` entry point is the modular foundation API; its
routes provide a separate API surface and omit the documents, eligibility,
feedback, and session endpoints used by the frontend.

LLM generation is disabled by default. To enable OpenAI for a local backend
process, set `HAQI_LLM_PROVIDER=openai` and provide `OPENAI_API_KEY` through
the process environment. `HAQI_LLM_MODEL` is optional and defaults to
`gpt-4o-mini`. Provider or validation failures preserve the deterministic
legacy answer. The current Docker Compose backend does not pass the LLM
environment variables to its container.

For frontend development, start the API above and run `cd frontend`, `npm ci`,
and `npm run dev` in a second terminal. Vite proxies `/api/v1` to
`http://127.0.0.1:8000` locally and to `http://backend:8000` in Compose.
For a static production deployment, route `/api/v1` to the backend on the
same origin or set `VITE_API_URL` to the public API base URL before building.
If containers fail, inspect `docker compose logs <service>` and verify ports
5432, 5000, 5173, and 8000 are available.
