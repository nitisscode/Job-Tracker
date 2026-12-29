# API

Base URL (development): `http://127.0.0.1:8000`

Interactive documentation: `http://127.0.0.1:8000/api/docs/`

Protected endpoints expect `Authorization: Bearer <access_token>`.

List endpoints are paginated: `count`, `next`, `previous`, `results`. Use `page` and `page_size` (max 100).

## Auth

### Register

`POST /api/auth/register/`

```json
{ "email": "ada@example.com", "password": "StrongPass123!", "first_name": "Ada" }
```

Returns `201` with `user` and `tokens`.

### Login with password

`POST /api/auth/login/`

```json
{ "email": "ada@example.com", "password": "StrongPass123!" }
```

### Request login OTP

`POST /api/auth/otp/request/`

```json
{ "email": "ada@example.com" }
```

Always returns the same success message. The OTP is stored hashed with `pbkdf2_otp_sha256` (1,200 iterations). Passwords use Django’s default hasher (1,000,000 iterations). When `RESEND_API_KEY` is set, the code is emailed through Resend.

### Verify login OTP

`POST /api/auth/otp/verify/`

```json
{ "email": "ada@example.com", "code": "123456" }
```

### Refresh token

`POST /api/auth/token/refresh/`

```json
{ "refresh": "<jwt>" }
```

### Current user

`GET /api/auth/me/`  
`PATCH /api/auth/me/` — `first_name`, `last_name`

### Settings

`GET /api/auth/settings/`  
`PATCH /api/auth/settings/`

Fields: `theme` (`light` | `dark` | `system`), `timezone`, `default_page_size`, `email_notifications`, `default_job_status`.

## Jobs

Jobs can come from any portal. If `source` is omitted, the API stores the job URL host.

`GET /api/jobs/` — filter by `status`, `source`, `location`, `work_mode`, `employment_type`; search `company_name`, `job_title`, `source`, `location`; order by `created_at`, `updated_at`.

`POST /api/jobs/`  
`GET|PUT|PATCH|DELETE /api/jobs/{id}/`

`GET /api/jobs/{id}/activities/`  
`POST /api/jobs/{id}/activities/` — `{ "description": "Note text" }`

A user can only access their own jobs.

## AI

The Gemini API key stays on the server. These endpoints use the signed-in user's profile.

`POST /api/ai/answers/`

```json
{
  "questions": [{ "index": 0, "question": "Why do you want this role?", "current_value": "" }],
  "job_title": "Backend Engineer",
  "company_name": "Acme",
  "job_description": "Build APIs.",
  "job_url": "https://example.com/jobs/1"
}
```

Returns `{ "answers": [{ "index": 0, "question": "...", "answer": "..." }] }`. At most 8 questions.

`POST /api/ai/improve/`

```json
{ "kind": "about", "text": "Python developer." }
```

`kind` is `about` or `experience`. Optional `company_name` and `job_title` can be sent for experience text. Returns `{ "text": "..." }`.

## Dashboard

`GET /api/dashboard/stats/`

```json
{ "total": 1, "by_status": { "saved": 1, "applied": 0 } }
```

## Health

`GET /api/health/`

`GET /api/ping/` — keep-alive check that does not use the database or cache.
