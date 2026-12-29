# Architecture

JobTracker is a modular monolith. Three clients share one Django REST API and one JWT authentication system.

```
React dashboard          Chrome extension
        \                      /
         \                    /
          REST API + JWT
                 |
     Django REST Framework
                 |
            PostgreSQL
```

## Current status

| Component | Status |
| --- | --- |
| Django project, split settings, PostgreSQL | Implemented |
| Email signup, password login, OTP login | Implemented |
| User settings | Implemented |
| Job models and job APIs | Implemented |
| React dashboard | Separate repo: `D:\projects\Job-Tracker-Web` |
| Chrome extension | Implemented in `D:\projects\Job-Tracker-ext` |
| AI app | Gemini answers unmatched form fields and improves profile descriptions |
| Redis, Celery, AI job extraction | Later phases |

Local cache uses Django’s in-memory backend for OTP rate limits, settings, and dashboard stats. Redis can replace it later without changing API contracts.

## Backend layout

```
Job-Tracker/
├── config/                 # Project settings, URLs, WSGI/ASGI
│   └── settings/
│       ├── base.py
│       ├── development.py
│       └── production.py
├── apps/
│   ├── accounts/           # Custom User
│   ├── jobs/               # Job tracking
│   ├── profiles/           # Applicant profile
│   └── ai/                 # AI features
├── requirements/
└── manage.py
```

## Design decisions

- **Custom user from day one.** Django recommends setting `AUTH_USER_MODEL` before the first migration. `User` extends `AbstractUser` and uses a UUID primary key.
- **Environment-specific settings.** Secrets and database credentials come from environment variables. Development enables CORS for the Vite origin; production does not.
- **Modular apps.** Domain logic lives in Django apps under `apps/`. The `jobs` app exists now so Phase 2 does not require a project layout change.
- **No Redis or Celery yet.** Those are added only when reminders and background work are implemented.

## Data isolation

Every future business record belongs to a user. Querysets will be scoped to the authenticated user. Client-supplied user IDs will not be trusted.

## Local database

PostgreSQL runs in Docker as `jobtracker-db`. The container listens on host port **5434** because **5432** is already occupied on this machine.
