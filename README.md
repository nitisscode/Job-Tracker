# JobTracker

Personal job application management system.

This repository is the **backend root** and contains only the Django API. Related clients live in separate folders:

- Backend API: `D:\projects\Job-Tracker`
- React dashboard: `D:\projects\Job-Tracker-Web`
- Chrome extension: `D:\projects\Job-Tracker-ext`

Current work includes authentication, job tracking APIs, and user settings. See [PROJECT_GUIDE.md](PROJECT_GUIDE.md) for the full development plan.

## Repository layout

```
Job-Tracker/
├── config/                  # Django settings, URLs, WSGI/ASGI
├── apps/                    # Django apps
├── requirements/
├── docs/                    # Project documentation
├── .cursor/rules/           # Persistent project rules
├── manage.py
├── docker-compose.yml       # Local stack: database, API, dashboard, extension build
├── Dockerfile               # Django API image
├── .gitignore
├── PROJECT_GUIDE.md
└── README.md
```

## Prerequisites

- Python 3.11
- Docker Desktop
- Git

Host port `5432` is already used on this machine, so JobTracker PostgreSQL is published on **5434**.

## Run everything with Docker

With `D:\projects\Job-Tracker-Web` and `D:\projects\Job-Tracker-ext` next to this folder, and `.env` configured:

```powershell
docker compose up -d --build
```

- Dashboard: http://localhost:5173
- API: http://127.0.0.1:8000
- PostgreSQL: `localhost:5434`
- Redis: `127.0.0.1:6379`
- Extension: built into `D:\projects\Job-Tracker-ext\dist`. Load that folder once from `chrome://extensions`, and click **Reload** there after each rebuild.

The API applies migrations on start. With `APP_ENV=development`, uploaded resumes stay in `./media`. Production (`APP_ENV=production`) stores them in the Neon S3 bucket. Database data stays in the `jobtracker_data` volume.

Stop the stack with `docker compose down`.

## Setup without Docker for the API

1. Copy the environment file and set real values:

```powershell
copy .env.example .env
```

Generate a Django secret key. Do not commit `.env`. Docker Compose and Django both read this file.

2. Start PostgreSQL and Redis:

```powershell
docker compose up -d db redis
```

3. Create a virtual environment and install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements\development.txt
```

4. Run checks and migrations:

```powershell
python manage.py check
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

5. Open:

- Health: http://127.0.0.1:8000/api/health/
- Admin: http://127.0.0.1:8000/admin/
- API docs: http://127.0.0.1:8000/api/docs/

## What exists

- Email signup and password login
- Email OTP login with hashed, low-iteration OTP codes, sent through Resend when `RESEND_API_KEY` is set
- User profile and settings
- Job applications from any portal, with duplicate detection
- Activity history, dashboard stats, filtering, search, and pagination
- JWT authentication, CORS for `localhost:5173` and the Chrome extension, OpenAPI docs, and health check
- Chrome extension job saver in `D:\projects\Job-Tracker-ext`
- Gemini-backed answers for unmatched application fields, and rewritten profile descriptions

## Documentation

- [PROJECT_GUIDE.md](PROJECT_GUIDE.md) — architecture, phases, and workflow
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — current system design
- [docs/API.md](docs/API.md) — implemented API endpoints
- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) — free deployment on Render, Neon, Netlify, and GitHub
