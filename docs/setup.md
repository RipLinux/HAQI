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
