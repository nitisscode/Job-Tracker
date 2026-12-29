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
- Neon **Object Storage** (optional). This is not an AWS account. Neon uses `AWS_*` names because the API is S3-compatible. In the Neon console: enable Object Storage, create a bucket, create a credential with `storage:read` and `storage:write`, then on Render set:

  | Neon field | Render env |
  | --- | --- |
  | `region` | `AWS_REGION` |
  | `s3_endpoint` | `AWS_ENDPOINT_URL_S3` |
  | `token_id` | `AWS_ACCESS_KEY_ID` |
  | `s3_secret_access_key` | `AWS_SECRET_ACCESS_KEY` |
  | bucket name | `AWS_S3_BUCKET` (`assets` is fine) |

  If these are unset, resumes are stored in Postgres so the API still boots.

Check `https://<api>.onrender.com/api/health/`.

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
