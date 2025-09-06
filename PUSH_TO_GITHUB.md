# 🚀 Push Family Sync to GitHub (Easiest Path)

### 1) Create an empty repo on GitHub
- Go to https://github.com/new
- Name it something like `family-sync`
- **Do not** initialize with a README

### 2) On your computer, unzip the bundle and run these commands
Replace `<YOUR_GITHUB_URL>` with the HTTPS URL GitHub shows you (e.g., `https://github.com/yourname/family-sync.git`).

```bash
cd /path/to/family_sync_bundle
git init
git add .
git commit -m "Initial commit: Family Sync READY_BETA"
git branch -M main
git remote add origin <YOUR_GITHUB_URL>
git push -u origin main
```

### 3) Deploy (optional, later)
- Backend → Render (see DEPLOY_VERCEL.md)
- Frontend → Vercel (same guide)
