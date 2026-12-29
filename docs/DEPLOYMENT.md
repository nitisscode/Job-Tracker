# Deployment

Free hosting layout:

| Part | Host |
| --- | --- |
| API | Render free web service |
| Redis cache | Render free Key Value |
| PostgreSQL | Neon free plan |
| Dashboard | Netlify |
| Chrome extension | GitHub Releases |
| Keep-alive ping | Backend thread in gunicorn (every 10 minutes) |

## 1. Database on Neon

Create a Neon project in the Singapore region. Use the same keys as local `.env`: `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`. Neon hosts get `sslmode=require` automatically.

## 2. API on Render

Create a Blueprint from `nitisscode/Job-Tracker`. `render.yaml` creates the API and the cache. Production is configured only in the Render env (do not put prod secrets in local `.env`). Fill in the same names you use locally:

- `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` from Neon Postgres
- `CORS_ALLOWED_ORIGINS`: the Netlify site URL, for example `https://your-site.netlify.app`
- `RESEND_API_KEY` and `GEMINI_API_KEY`
- Object storage from the Neon **storage credential** (not the Postgres keys): `AWS_REGION` / `S3_REGION`, `AWS_ENDPOINT_URL_S3` / `S3_ENDPOINT`, `AWS_ACCESS_KEY_ID` / `S3_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` / `S3_SECRET_ACCESS_KEY`, `AWS_S3_BUCKET` / `S3_BUCKET`

Check `https://<api>.onrender.com/api/health/`.

Resumes use the Neon bucket when those storage keys are set; otherwise files go to local `media/`.

## 3. Keep the API awake

Render stops a free web service after 15 minutes without inbound traffic. Gunicorn starts a daemon thread from `config/wsgi.py` that GETs `https://<RENDER_EXTERNAL_HOSTNAME>/api/ping/` every 10 minutes (`KEEPALIVE_INTERVAL_SECONDS`). That request goes through Render's public URL so it counts as traffic.

Render sets `RENDER_EXTERNAL_HOSTNAME` automatically. Override with `KEEPALIVE_URL` if needed.

This only runs while the process is up. After a full spin-down, crash, or deploy, the first visitor (or a manual hit to `/api/ping/`) starts it again.

One always-on free service uses about 720 to 744 of Render's 750 free hours per month.

## 4. Dashboard on Netlify

Import `nitisscode/Job-Tracker-Web`. `netlify.toml` sets the build and routing. Add:

- `VITE_API_URL`: `https://<api>.onrender.com`
- `VITE_EXTENSION_URL`: `https://github.com/nitisscode/Job-Tracker-ext/releases/latest/download/jobtracker-extension.zip`

Redeploy after changing these values.

## 5. Extension on GitHub Releases

In `nitisscode/Job-Tracker-ext`, add GitHub Actions variables `API_URL` and `DASHBOARD_URL`. Run the **Build extension** workflow. It publishes `jobtracker-extension.zip` to the `latest` release.

Download and unzip it, then use **Load unpacked** on `chrome://extensions`.
