# Orion — Production Deployment Guide

Deploy the full stack in ~20 minutes:
- **Backend** → Railway (Python/FastAPI + Playwright)
- **Frontend** → Vercel (Next.js)
- **Database** → Railway Postgres + Redis plugins
- **CI/CD** → GitHub Actions (auto-deploy on push to main)

---

## Prerequisites

```bash
npm install -g vercel @railway/cli
```

---

## Step 1 — Push to GitHub

```bash
cd orion
git init
git add .
git commit -m "feat: initial Orion release"

# Create repo at github.com, then:
git remote add origin https://github.com/YOUR_USERNAME/orion.git
git push -u origin main
```

---

## Step 2 — Deploy Backend on Railway

### 2a. Create Railway project
```bash
cd backend
railway login
railway init          # creates new project
railway link          # link to project if already created
```

### 2b. Add infrastructure plugins
In the Railway dashboard for your project:
- **Add Plugin → Redis** → copy the `REDIS_URL`
- **Add Plugin → PostgreSQL** → copy the `DATABASE_URL`
  - Rename it to `POSTGRES_URL` in your service variables

### 2c. Set environment variables
In Railway dashboard → your service → **Variables**, add:

```
ANTHROPIC_API_KEY=sk-ant-...
REDIS_URL=<from Redis plugin>
POSTGRES_URL=<from Postgres plugin, replace postgresql:// with postgresql+asyncpg://>
APP_SECRET_KEY=<run: openssl rand -hex 32>
ENVIRONMENT=production
CORS_ORIGINS=https://your-app.vercel.app

# Add these as you configure each integration:
GOOGLE_CLIENT_ID=...
GOOGLE_CLIENT_SECRET=...
GOOGLE_REDIRECT_URI=https://your-backend.railway.app/api/auth/google/callback
TWILIO_ACCOUNT_SID=...
TWILIO_AUTH_TOKEN=...
OPENAI_API_KEY=...
AMADEUS_API_KEY=...
AMADEUS_API_SECRET=...
SERPAPI_KEY=...
```

### 2d. Deploy
```bash
cd backend
railway up
```

Railway will build the Dockerfile, install Playwright, and deploy.
Your backend URL will be: `https://your-project.railway.app`

### 2e. Verify
```bash
curl https://your-project.railway.app/health
# → {"status": "ok", "service": "orion-backend", ...}
```

---

## Step 3 — Deploy Frontend on Vercel

### 3a. Import from GitHub
```bash
cd frontend
vercel
# Follow prompts — link to your GitHub repo
```

Or go to **vercel.com/new** → Import your GitHub repo → select the `frontend/` folder as root.

### 3b. Set environment variables
In Vercel dashboard → your project → **Settings → Environment Variables**:

```
BACKEND_URL=https://your-project.railway.app
NEXT_PUBLIC_BACKEND_URL=https://your-project.railway.app
NEXT_PUBLIC_SUPABASE_URL=https://xxx.supabase.co    (optional)
NEXT_PUBLIC_SUPABASE_ANON_KEY=eyJ...                (optional)
```

### 3c. Deploy
```bash
vercel --prod
```

Your frontend URL: `https://orion-xyz.vercel.app`

---

## Step 4 — Wire up GitHub Actions CI/CD

### 4a. Add GitHub Secrets
Go to your GitHub repo → **Settings → Secrets and variables → Actions**:

| Secret | Value |
|--------|-------|
| `RAILWAY_TOKEN` | From Railway dashboard → Account → Tokens |
| `VERCEL_TOKEN` | From vercel.com/account/tokens |
| `VERCEL_ORG_ID` | From `.vercel/project.json` after `vercel` init |
| `VERCEL_PROJECT_ID` | From `.vercel/project.json` after `vercel` init |
| `ANTHROPIC_API_KEY` | For CI tests |
| `NEXT_PUBLIC_SUPABASE_URL` | Optional |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Optional |

### 4b. Test the pipeline
```bash
git push origin main
# → GitHub Actions builds, tests, and deploys both services automatically
```

---

## Step 5 — Update Google OAuth redirect URI

In Google Cloud Console → your OAuth app → Authorized redirect URIs, add:
```
https://your-project.railway.app/api/auth/google/callback
```

---

## Step 6 — Update Twilio webhook

In Twilio console → Messaging → WhatsApp sandbox → When a message comes in:
```
https://your-project.railway.app/api/whatsapp/webhook
```

---

## Step 7 — Custom domain (optional)

### Frontend (Vercel)
Vercel dashboard → Domains → Add `orionagent.com`
Point DNS: `CNAME @ cname.vercel-dns.com`

### Backend (Railway)
Railway dashboard → Settings → Custom Domain → Add `api.orionagent.com`
Point DNS: `CNAME api <railway-provided-target>`

Then update `CORS_ORIGINS` in Railway to include `https://orionagent.com`.

---

## Monitoring

### Railway
- **Logs**: `railway logs` or in dashboard
- **Metrics**: CPU, memory, request count — in Railway dashboard

### Vercel
- **Analytics**: Enable in Vercel dashboard → Analytics
- **Logs**: Function logs in Vercel dashboard → Logs

### Uptime monitoring (free)
- [UptimeRobot](https://uptimerobot.com) — ping `/health` every 5 mins
- Alert on Slack/email if down

---

## Scaling

Railway auto-scales based on CPU/memory.
For high traffic, in Railway:
- Increase **Replicas** (horizontal scaling)
- Upgrade **Plan** for more RAM (Playwright needs ~512MB per browser session)

For Vercel, Next.js edge functions handle unlimited scale automatically.

---

## Estimated costs

| Service | Free tier | Paid |
|---------|-----------|------|
| Railway | $5/mo credit | ~$10-20/mo for backend + DB |
| Vercel | Hobby (free) | Pro $20/mo for teams |
| Redis (Railway) | Included | — |
| Postgres (Railway) | Included | — |
| **Total** | **~$0 to start** | **~$20-40/mo production** |

---

## Quick reference

```bash
# Redeploy backend
cd backend && railway up

# Redeploy frontend
cd frontend && vercel --prod

# View backend logs
railway logs --tail

# Check env vars
railway variables

# Run locally against production DB
railway run uvicorn main:app --reload
```
