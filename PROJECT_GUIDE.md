# JobTracker – Complete development guide

## Project

**JobTracker – Personal Job Application Management System**

A web application with a Chrome extension to save job listings from LinkedIn, Naukri and company career pages.

| Layer | Choice |
| --- | --- |
| Backend | Django + DRF |
| Frontend | React + TypeScript |
| Database | PostgreSQL |
| Extension | Chrome MV3 |
| Authentication | JWT |
| Future tasks | Redis + Celery |

This repository is the **backend root**. The React dashboard lives in `D:\projects\Job-Tracker-Web`. The Chrome extension lives in `D:\projects\Job-Tracker-ext`.

---

## 1. Final application architecture

Three independent clients communicate with one backend.

```
React web dashboard          Chrome job saver
            \                      /
             \                    /
              REST API + JWT
                     |
         Django REST Framework
     Authentication · APIs · Validation · Business logic
                     |
                PostgreSQL
           Persistent application data
```

Future additions: Redis, Celery, AI job-description extraction and email notifications.

### How the application will work

1. You register and log in to the React dashboard.
2. You browse jobs on LinkedIn or Naukri.
3. You click the Chrome extension.
4. It extracts job information from the current page.
5. You review and save the job.
6. Django validates and stores it in PostgreSQL.
7. The job immediately appears in your React dashboard.
8. You update its status as your application progresses.

The extension and React dashboard will use the same API and authentication system.

---

## 2. Repository structure

Backend repository:

```
Job-Tracker/
├── config/                  # Django settings, URLs, WSGI/ASGI
├── apps/                    # Django apps
├── requirements/
├── manage.py
├── docs/
│   ├── API.md
│   └── ARCHITECTURE.md
├── .gitignore
├── PROJECT_GUIDE.md
└── README.md
```

Frontend repository, with app files at the project root:

```
Job-Tracker-Web/
├── src/
├── public/
├── package.json
├── vite.config.ts
└── README.md
```

Extension repository, with extension files at the project root:

```
Job-Tracker-ext/
├── manifest.json
├── src/
├── package.json
└── README.md
```

Directory purpose:

| Path | Purpose |
| --- | --- |
| `Job-Tracker/` | Backend repository root: Django project, apps, API, and persistence |
| `Job-Tracker-Web/` | React dashboard used after login |
| `Job-Tracker-ext/` | Chrome extension that extracts and saves jobs |
| `Job-Tracker/docs/` | Architecture and API documentation |
| `Job-Tracker/.cursor/rules/` | Persistent coding and architecture rules |

---

## 3. Development roadmap

Finish each phase with working code and tests. Do not generate the entire application in one go.

1. **Phase 1 – Project foundation**  
   Project setup, Django configuration, PostgreSQL, React setup and environment configuration.
2. **Phase 2 – Backend development**  
   Custom user model, JWT authentication, job models, serializers, APIs, permissions and filtering.
3. **Phase 3 – Job tracking features**  
   Status updates, activity history, notes, duplicate detection and dashboard statistics.
4. **Phase 4 – React dashboard**  
   Login, dashboard, job listing, job details, forms, filters and Kanban board.
5. **Phase 5 – Chrome extension**  
   Manifest V3, popup, content scripts, page extraction and saving jobs.
6. **Phase 6 – Advanced features**  
   Recruiter contacts, reminders, interview tracking and follow-ups.
7. **Phase 7 – Automation and AI**  
   AI job-description extraction, resume matching, Celery and Redis reminders.
8. **Phase 8 – Deployment**  
   Docker, production PostgreSQL, frontend hosting, backend deployment and extension packaging.

Phase 1 starts with the backend foundation in this repository. The React app lives in `Job-Tracker-Web`. The Chrome extension lives in `Job-Tracker-ext`.

---

## 4. Project instructions

Persistent rules live in `.cursor/rules/project.mdc`. They cover architecture, backend conventions, frontend conventions, and general working rules.

Working approach:

- Use Agent mode for implementing features across multiple files.
- Use Ask mode to understand architecture or debug without changing files.
- Review proposed file changes before accepting them.
- Run terminal commands and inspect their output.
- Ask for an explanation of any unfamiliar implementation.
- Do not modify the entire project without reviewing the changes.

---

## 5. Phase 1 – Project initialization

### Git and ignore rules

Initialize Git if needed. Keep `.env`, virtualenvs, `node_modules`, and build output out of version control.

### Backend foundation

Use a custom user model at the start. Django recommends this because changing `AUTH_USER_MODEL` after migrations and user data exist is considerably more complicated.

The first user model inherits from `AbstractUser`. Django authentication is reused rather than reimplemented.

Backend requirements:

1. Python 3.11
2. Django 5.2 and Django REST Framework
3. PostgreSQL
4. SimpleJWT
5. django-filter
6. django-cors-headers
7. drf-spectacular

```
Job-Tracker/
    config/
        settings/
            base.py
            development.py
            production.py
        urls.py
        asgi.py
        wsgi.py
    apps/
        accounts/
        jobs/
    requirements/
        base.txt
        development.txt
        production.txt
    manage.py
    .env.example
```

Implementation requirements:

- Custom `User` model inheriting from `AbstractUser`
- `AUTH_USER_MODEL` set before initial migrations
- Settings separated by environment
- Configuration and secrets loaded from environment variables
- PostgreSQL configured from environment variables
- DRF and JWT authentication configured
- Swagger/OpenAPI documentation configured
- CORS for localhost:5173 in development only
- Appropriate password validators
- Health-check endpoint
- Django app configurations created
- No job models or business APIs yet

### Environment variables

Copy `.env.example` to `.env` and put real credentials only in the local `.env` file. Docker Compose and Django both read that file.

Never share actual passwords or secret keys in prompts, Git commits, or public repositories.

Example backend variables:

```
DJANGO_SECRET_KEY=replace-this
DJANGO_DEBUG=True

DB_NAME=jobtracker
DB_USER=postgres
DB_PASSWORD=your_password
DB_HOST=localhost
DB_PORT=5434

ALLOWED_HOSTS=localhost,127.0.0.1
```

---

## 6. PostgreSQL setup

Use PostgreSQL from the beginning.

**Option A: Local PostgreSQL**

```sql
CREATE DATABASE jobtracker;
```

**Option B: Docker PostgreSQL**

Use the root `docker-compose.yml`, then:

```powershell
docker compose up -d db
```

Do not run two PostgreSQL servers on the same host port. On this machine, port 5432 is already in use, so JobTracker publishes PostgreSQL on **5434**.

---

## 7. Initial migrations and Milestone 1

```powershell
python manage.py check
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open:

- http://127.0.0.1:8000/api/health/
- http://127.0.0.1:8000/admin/
- http://127.0.0.1:8000/api/docs/

**Milestone 1:** Django starts successfully and connects to PostgreSQL.

---

## 8. Phase 2 – Backend implementation

Recommended models:

| Model | Responsibility |
| --- | --- |
| User | Application account |
| JobApplication | Job listing and application status |
| ApplicationActivity | Application history |
| Contact | Recruiter and HR details |
| Reminder | Follow-ups and interviews |

For the first backend release, implement only `User`, `JobApplication` and `ApplicationActivity`.

### JobApplication fields

```
id
user
company_name
job_title
job_url
source
location
work_mode
employment_type
description
salary_min
salary_max
status
applied_at
notes
created_at
updated_at
```

Additional design decisions:

- UUID primary keys
- ForeignKey to the user
- Database indexes for user and status
- Unique job URL per user where appropriate, using normalized URLs or an application-level duplicate check rather than blindly enforcing uniqueness on the raw URL
- Salary validation
- Status transition history
- Saved and Applied must be separate statuses
- Every job belongs to a user
- Design for multiple users
- Avoid duplicate job entries for the same user

### REST APIs

- Serializers, views/ViewSets, URL routing
- User-scoped querysets
- Authenticated access
- Create, retrieve, update, partial update and delete
- Filtering by status and source
- Search by company name and job title
- Ordering by created_at and updated_at
- Pagination
- Validate `salary_min <= salary_max`
- Prevent duplicate job entries for the same user
- Document endpoints with drf-spectacular

**Critical security requirement:** a user must never access or modify another user's jobs, even if they know the UUID. Do not trust a user ID supplied by the client. Assign the authenticated user on the server.

### Activity tracking

- Automatically create an activity when a job is saved
- Create a status-change activity when status changes
- Do not create status-change activities when status is unchanged
- Allow users to add notes to a job's activity history
- Expose an API to retrieve a job's activity timeline
- Restrict activity access to the owner of the related job
- Keep business logic in a service layer
- Avoid Django signals for core business operations unless there is a strong reason

---

## 9. Phase 3 – React dashboard

Use React, TypeScript, Vite, React Router, TanStack Query, Axios and Tailwind CSS.

| Page | Functionality |
| --- | --- |
| Login | User authentication |
| Register | Account creation |
| Dashboard | Application statistics |
| All Jobs | Job listing and search |
| Saved Jobs | Jobs not yet applied |
| Applied Jobs | Submitted applications |
| Interviews | Interview tracking |
| Job Details | Full information and history |
| Settings | User profile and preferences |

Frontend foundation:

- Clean scalable architecture
- Routing and reusable application layout
- Sidebar navigation and header with user profile menu
- Axios API client and centralized error handling
- Authentication context or provider
- Reusable loading, error and empty-state components
- Environment variables for the backend API URL
- Modern, professional, responsive SaaS dashboard design

Job management pages must connect to the actual Django APIs. Do not use hardcoded mock data in the completed implementation. Follow existing backend API contracts. Do not invent endpoint URLs or response fields.

Recommended later: a Kanban board for Saved / Applied / Interview / Offer, with drag-and-drop status changes that record activity.

---

## 10. Phase 4 – Chrome extension

Develop the extension in `D:\projects\Job-Tracker-ext`, separately from React. Keep files at that repo root.

```
Job-Tracker-ext/
├── manifest.json
├── src/
│   ├── popup/
│   ├── content/
│   │   ├── linkedin.ts
│   │   ├── naukri.ts
│   │   └── generic.ts
│   ├── services/
│   └── background/
└── package.json
```

| Website | Extraction approach |
| --- | --- |
| LinkedIn | DOM selectors |
| Naukri | DOM selectors |
| Company websites | Generic extraction |

For company career pages, start with generic extraction based on common HTML metadata and structured data such as JSON-LD. Selectors can break when websites change their HTML, so extraction logic must be independently updatable.

Security:

- Minimum required host permissions
- Do not request access to all websites unnecessarily
- Do not collect page content without an explicit user action
- Do not expose API secrets
- Never store passwords in extension storage
- Do not bypass website access restrictions or anti-bot protections

Keep a manual fallback when extraction fails. Test LinkedIn and Naukri on actual job detail pages, not just search results.

For JWT authentication, use a short-lived access token and a carefully designed refresh flow. Avoid putting long-lived credentials in ordinary webpage-accessible storage.

---

## 11. Phase 5 – Advanced features

| Feature | Implementation |
| --- | --- |
| Recruiter management | Contacts model |
| Interview scheduling | Reminders model |
| Follow-up reminders | Celery Beat |
| Email notifications | Email backend |
| Resume storage | File storage |
| AI JD analysis | LLM API |
| Resume matching | Skill extraction |
| Application analytics | Aggregated SQL queries |
| CSV import/export | Django + CSV processing |

Resume matching scores are advisory, not an objective hiring probability.

---

## 12. Phase 6 – Testing and deployment

Do not wait until the end to test.

Backend:

- pytest
- pytest-django
- DRF APIClient

Cover registration, authentication, job CRUD, duplicate detection, user data isolation, status-change activity creation, filtering and pagination.

Frontend:

- Vitest
- React Testing Library
- Playwright for end-to-end tests

Deployment:

- React frontend on static hosting
- Django backend in Docker with Gunicorn
- PostgreSQL as a managed database or Docker volume
- Chrome extension loaded locally during development and packaged for distribution when ready

---

## 13. How to work on this project

Do not implement every prompt in one session. Follow this cycle:

1. **Understand** the feature and proposed architecture
2. **Plan** which files need to be created or modified
3. **Implement** one feature
4. **Review** the code changes and important decisions
5. **Test** migrations, API tests and manual checks
6. **Commit** the working implementation

Before a new feature, inspect the existing project and explain relevant components, files to change, database changes, API contract changes, and tests. Do not implement yet.

When debugging, identify the root cause first, then apply the smallest appropriate fix.

Commit after every working milestone. Do not commit `.env`, credentials or private user data.

---

## 14. Immediate action plan

Complete Phase 1 before moving on.

- [x] Create JobTracker folder and open it
- [x] Initialize Git
- [x] Create `.cursor/rules/project.mdc`
- [x] Create the initial project directory structure
- [x] Generate Django backend foundation
- [x] Configure PostgreSQL
- [x] Create custom User model and initial migrations
- [x] Verify Django server and admin panel

Rules to follow throughout:

1. Do not make architectural decisions without explaining them, especially database relationships, authentication and API permissions.
2. Do not introduce Redis, Celery or microservices immediately.
3. Do not move to the next phase until the current one works.
