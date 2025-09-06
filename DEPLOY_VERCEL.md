# 🚀 Deploy to GitHub + Vercel (Frontend) and Render (Backend)

## Repo layout
- `web/` → static frontend (dashboard, Quick Add, Forms Hub)
- `scripts/` → FastAPI backend (server.py), run with Uvicorn
- `data/` → local data (use Render disk or a DB when you scale)

## Step 1 — Push to GitHub
1. Create a GitHub repo and push the entire `family_sync_bundle` folder.
2. Keep `vercel.json` at repo root.

## Step 2 — Backend on Render (recommended)
1. Create a **Render Web Service** from your GitHub repo.
2. **Root directory:** `scripts`
3. **Build command:** `pip install -r requirements.txt`
4. **Start command:** `uvicorn server:app --host 0.0.0.0 --port $PORT`
5. Add env var **ALLOWED_ORIGINS** to include your Vercel domain (e.g., `https://your-frontend.vercel.app`).
6. (Optional) Add a **Persistent Disk** if you want CSVs/files to persist across deploys.

Note: You’ll get a URL like `https://family-sync-backend.onrender.com`

## Step 3 — Frontend on Vercel
1. In Vercel, **Import Project** from GitHub.
2. In **Project Settings → Root Directory**, set **`web`** (so only the frontend is deployed).
3. Keep **Framework Preset** as **Other** (static site).
4. Add an environment variable (if you like) for **NEXT_PUBLIC_BACKEND_URL** (even though it’s static, it helps keep config centralized).

## Step 4 — Wire the API
1. Edit `vercel.json` in the repo root and replace:
   - `RENDER_BACKEND_URL` with your Render URL (no trailing slash).
   - Example: `"https://family-sync-backend.onrender.com"`
2. Commit & redeploy.
3. Your frontend will now proxy `/api/*` calls to your backend with no CORS fuss.

## Step 5 — Test
- Open your Vercel site and try:
  - Quick Add → adds to extras (should hit `/api/extras` via proxy)
  - Forms Hub → load templates, capture signature, generate PDF
  - Auto-Plan + Rebuild

## Local dev
- Run backend locally: `uvicorn server:app --reload --port 5057`
- Open `web/index.html` from a local server (or use Vite/Live Server) and set `ALLOWED_ORIGINS=http://localhost:PORT`

## Notes on Storage
- Serverless (Vercel Functions) can’t persist files reliably. That’s why we host the backend on **Render** (or Railway/Fly.io) where you can attach a disk or migrate to a DB later.
- When you’re ready, move from CSV files to Postgres/Supabase for multi-user scale.

