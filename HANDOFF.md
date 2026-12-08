# DocuMind AI — Handoff Document

> **Purpose:** ไฟล์นี้สรุปสถานะโปรเจกต์ทั้งหมด เพื่อให้ developer หรือ AI session ใหม่ทำงานต่อได้ทันทีโดยไม่ต้องย้อนอ่านประวัติ conversation
>
> **Last updated:** 2026-12-08
> **Current phase:** Phase 3 — Document Upload & Storage ✅ เสร็จสมบูรณ์
> **Next phase:** Phase 4 — PDF Processing & AI Summary

---

## 1. TL;DR

| รายการ | สถานะ |
|---|---|
| Project location | `C:\Project1` |
| Git branch | `main` |
| HEAD commit | `6f1b4d7 feat: implement phase 3 document upload and storage` |
| Working tree | สะอาด (ไม่มีไฟล์ค้าง) |
| Phase 1 — Project Setup | ✅ เสร็จ |
| Phase 2 — Database & Authentication | ✅ เสร็จ |
| Phase 3 — Document Upload & Storage | ✅ เสร็จ |
| Phase 4 — PDF Processing & AI Summary | ⏳ ยังไม่เริ่ม |
| Backend tests | ✅ 29 passed |
| Ruff lint/format | ✅ ผ่าน |
| Frontend build/lint | ✅ ผ่าน |
| Docker services | ✅ API, PostgreSQL, Redis, S3Mock, Worker healthy |
| Frontend dev server | ❌ หยุดอยู่ (ต้องรันเอง) |

**เกณฑ์ผ่าน Phase 3 ที่ตรวจแล้ว:**
- อัปโหลด PDF ผ่าน HTTP จริงได้ (`202`)
- List / Detail / Status / File / Delete ใช้งานได้
- Object ใน S3 หายจริงหลังลบเอกสาร
- user A ไม่เห็น/แก้ไขเอกสารของ user B (`404`)
- magic bytes, ขนาด, จำนวนหน้า และ quota ทั้ง 3 ระดับถูกบังคับใช้
- `/api/v1/health/ready` = `200 ok`

---

## 2. Current Runtime State (ณ เวลาที่เขียน)

Docker containers กำลังทำงาน:

| Service | Container | Status | Port |
|---|---|---|---|
| API | `documind-api` | healthy | 8000 |
| PostgreSQL | `documind-postgres` | healthy | 5432 |
| Redis | `documind-redis` | healthy | 6379 |
| S3Mock | `documind-s3mock` | healthy | 9090 |
| Celery Worker | `documind-worker` | running | — |

URLs:
- API: http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- Readiness: http://localhost:8000/api/v1/health/ready
- Frontend: http://localhost:5173 (ยังไม่รัน)

---

## 3. Environment / Machine Context

- **OS:** Windows (PowerShell)
- **Project path:** `C:\Project1` (ย้ายออกจาก OneDrive แล้ว)
- **Python:** 3.12.10
  - Executable: `%LOCALAPPDATA%\Programs\Python\Python312\python.exe`
  - Virtualenv: `C:\Project1\backend\.venv`
- **Node.js:** 24.x
- **Docker Desktop:** 4.94.0
  - Executable: `C:\Users\Biscuits\AppData\Local\Programs\DockerDesktop\Docker Desktop.exe`
  - **หมายเหตุ:** path นี้ไม่ใช่ `C:\Program Files\Docker\...` แบบปกติ
- **Docker Engine:** 29.8.2
- **PowerShell execution policy:** ปิดสคริปต์ `.ps1`
  - ทำให้ `npm` (ไฟล์ `npm.ps1`) ใช้ไม่ได้
  - **ใช้ `npm.cmd` แทน** หรือตั้ง `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`

---

## 4. First-Time Setup (เครื่องใหม่)

### 4.1 สิ่งที่ต้องมี

- Git
- Python 3.12
- Node.js 20+ (ทดสอบด้วย 24)
- Docker Desktop (เปิดและรอจน daemon พร้อม)

### 4.2 เตรียมโปรเจกต์

ถ้ายังไม่มี repo บนเครื่องใหม่ ให้คัดลอกโฟลเดอร์ `C:\Project1` ทั้งก้อน (รวม `.git`) หรือ clone จาก remote ถ้ามีในอนาคต

> ปัจจุบัน **ยังไม่มี git remote** — repo เป็น local เท่านั้น

### 4.3 สร้าง `.env`

```powershell
cd C:\Project1
Copy-Item .env.example .env
```

จากนั้นแก้ค่าอย่างน้อย:
- `JWT_SECRET` — ต้องยาว ≥ 32 bytes
- `APP_SECRET_KEY`
- `POSTGRES_PASSWORD`
- S3 credentials (dev ใช้ `s3mock` / `s3mock` ได้)

สร้าง secret แบบสุ่ม:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

> `.env` อยู่ที่ root เท่านั้น และถูก gitignore ห้าม commit
> Docker Compose และ Backend ที่รันบน host อ่านไฟล์เดียวกัน

### 4.4 เปิด infrastructure + API + Worker

```powershell
cd C:\Project1
docker compose up -d --build
docker compose ps
```

### 4.5 รัน migration

```powershell
docker compose exec api alembic upgrade head
```

ตรวจสอบ:

```powershell
docker compose exec api alembic current
# ต้องได้ 0002_documents (head)
```

### 4.6 ตรวจ readiness

```powershell
Invoke-RestMethod http://localhost:8000/api/v1/health/ready
```

ต้องได้ `status: ok` และ services ทั้ง 3 เป็น `ok`

### 4.7 เปิด Frontend

```powershell
cd C:\Project1\frontend
npm.cmd install
npm.cmd run dev
```

เปิด http://localhost:5173

---

## 5. Architecture Overview

```text
┌─────────────────────────────┐
│  React + TypeScript (Vite)  │
│  TanStack Query + Router    │
└──────────────┬──────────────┘
               │ HTTP REST (JSON)
               ▼
┌─────────────────────────────┐
│      FastAPI (Backend)      │
│  /health · /auth · /me      │
│  /documents                 │
└───┬───────────┬─────────────┘
    │           │
    │           ├──────────────► PostgreSQL 16
    │           │
    │           ├──────────────► Redis 7 ◄──── Celery Worker
    │           │
    │           └──────────────► S3Mock (dev) / R2–S3 (prod)
    │
    └── readiness checks ยิงจริงทั้ง 3 บริการ
```

### Services

| Service | หน้าที่ |
|---|---|
| `api` | FastAPI, auth, health checks |
| `worker` | Celery worker (ยังไม่มี task จริง) |
| `postgres` | ฐานข้อมูลหลัก |
| `redis` | rate limit + Celery broker/result backend |
| `s3mock` | object storage สำหรับ dev (S3-compatible) |

---

## 6. Repository Structure

```text
C:\Project1\
├── backend\
│   ├── app\
│   │   ├── api\
│   │   │   ├── deps.py              # get_current_user (Bearer JWT)
│   │   │   └── v1\
│   │   │       ├── auth.py          # register/login/refresh/logout
│   │   │       ├── documents.py     # upload/list/detail/status/file/delete
│   │   │       ├── health.py        # liveness/readiness
│   │   │       ├── router.py        # รวม router ทั้งหมด
│   │   │       └── users.py         # GET /me
│   │   ├── core\
│   │   │   ├── config.py            # pydantic-settings, อ่าน .env root
│   │   │   ├── errors.py            # AppError + error envelope
│   │   │   ├── logging.py           # JSON logging + request_id
│   │   │   └── security.py          # Argon2, JWT, refresh token hash
│   │   ├── models\
│   │   │   ├── document.py          # documents
│   │   │   ├── user.py              # users
│   │   │   └── refresh_token.py     # refresh_tokens
│   │   ├── schemas\
│   │   │   ├── auth.py
│   │   │   ├── document.py
│   │   │   └── health.py
│   │   ├── services\
│   │   │   ├── auth_service.py      # register/login/rotate/revoke
│   │   │   ├── document_service.py  # upload validation, quota, ownership
│   │   │   ├── health_service.py
│   │   │   ├── rate_limit.py        # Redis fixed-window
│   │   │   └── storage_service.py   # boto3 S3 upload/get/delete
│   │   ├── workers\
│   │   │   └── celery_app.py
│   │   ├── database.py              # SQLAlchemy engine/session/Base
│   │   └── main.py
│   ├── alembic\
│   │   ├── env.py
│   │   ├── script.py.mako
│   │   └── versions\
│   │       ├── 0001_auth.py
│   │       └── 0002_documents.py
│   ├── alembic.ini
│   ├── tests\
│   │   ├── conftest.py              # test DB + Redis + S3 bucket fixtures
│   │   ├── test_auth.py
│   │   ├── test_documents.py
│   │   └── test_health.py
│   ├── Dockerfile
│   ├── requirements.txt
│   └── pyproject.toml
├── frontend\
│   ├── src\
│   │   ├── components\              # AppShell, ServiceCard, StatusPill, Brand
│   │   ├── hooks\                   # useHealth
│   │   ├── pages\                   # Overview, NotFound
│   │   ├── services\                # fetch wrapper
│   │   └── types\
│   └── package.json
├── docker-compose.yml
├── .env                             # gitignored — มี secret จริง
├── .env.example
├── .dockerignore
├── .gitignore
├── README.md
└── HANDOFF.md                       # ไฟล์นี้
```

---

## 7. What Is Already Implemented

### 7.1 Phase 1 — Project Setup ✅

- Git repo และโครงสร้าง frontend/backend
- FastAPI app พร้อม:
  - `/api/v1/health` (liveness)
  - `/api/v1/health/ready` (ตรวจ PostgreSQL + Redis + S3 จริง)
- JSON structured logging พร้อม `request_id`
- Error envelope กลาง (`{"error": {"code", "message", "details"}}`)
- SQLAlchemy engine/session พร้อมใช้
- boto3 S3 client (path-style, รองรับ S3Mock/R2/S3)
- Celery app + worker เชื่อม Redis
- React 19 + TypeScript + Vite + Tailwind v4 + React Router + TanStack Query
- หน้า Overview แสดงสถานะ services แบบ real-time (poll ทุก 15 วินาที)
- Docker Compose: postgres, redis, s3mock, api, worker
- Dockerfile เดียวใช้ทั้ง API และ Worker
- README, `.env.example`, `.gitignore`, `.dockerignore`
- Tests สำหรับ health + error envelope

### 7.2 Phase 2 — Database & Authentication ✅

**Database**
- `users` model
- `refresh_tokens` model
- Alembic migration แรก `0001_auth`
- `citext` extension สำหรับ email case-insensitive
- UUID primary keys ด้วย `gen_random_uuid()`
- TIMESTAMPTZ ทุก timestamp
- FK `refresh_tokens.user_id → users.id ON DELETE CASCADE`
- Index `refresh_tokens(user_id)`
- Unique `users(email)` และ `refresh_tokens(token_hash)`

**API**
- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/refresh`
- `POST /api/v1/auth/logout`
- `GET /api/v1/me`

**Security**
- Argon2 password hashing (`pwdlib[argon2]`)
- JWT HS256 (`PyJWT`) อายุ 15 นาที
- Refresh token เป็น opaque token อายุ 7 วัน
- เก็บเฉพาะ SHA-256 hash ของ refresh token ใน DB
- HttpOnly cookie (`refresh_token`, `Path=/api/v1/auth`, `SameSite=Lax`)
- Rotate refresh token ทุกครั้งที่ refresh
- ตรวจจับ reuse: token ที่ถูก revoke แล้วถูกนำมาใช้ → revoke ทุก active token ของ user
- Rate limit ด้วย Redis:
  - login 5 ครั้ง/นาที/IP
  - refresh 10 ครั้ง/นาที/IP
- `ALLOW_PUBLIC_SIGNUP=false` ปิดรับสมัครได้
- Login ใช้อีเมลแบบไม่สนตัวพิมพ์ (normalize + CITEXT)
- ใช้ dummy hash เมื่อไม่พบ user เพื่อลด timing attack

**Tests**
- 14 tests ทั้งหมดผ่าน
- ครอบคลุม register, duplicate email, login, cookie, `/me`, refresh rotation, reuse detection, logout, rate limit, signup disabled

### 7.3 Phase 3 — Document Upload & Storage ✅

**Database**
- `documents` model + Alembic migration `0002_documents`
- CHECK constraint `status IN ('queued','processing','completed','failed')`
- FK `documents.user_id → users.id ON DELETE CASCADE`
- Index `(user_id, created_at DESC)` และ `(status)`
- Unique `storage_key`

**Storage**
- `documents/{user_id}/{document_id}.pdf` ใน bucket เดียวกัน
- `storage_service.upload_pdf` / `open_pdf` / `delete_pdf`
- ตั้ง `request_checksum_calculation="when_required"` เพื่อความเข้ากันได้กับ S3Mock

**Upload validation**
- Content-Type ต้องเป็น PDF (หรือ octet-stream)
- ตรวจ magic bytes `%PDF-`
- จำกัดขนาดจาก `MAX_UPLOAD_SIZE_MB` (อ่านเป็น chunk ไม่โหลดทั้งไฟล์)
- เปิดด้วย PyMuPDF เพื่อนับหน้า; ไฟล์เสีย/มีรหัสผ่าน → `INVALID_PDF`
- จำกัด `MAX_PDF_PAGES`
- Quota รายวันตามเวลา Asia/Bangkok: ไฟล์/ผู้ใช้, หน้า/ผู้ใช้, ไฟล์ทั้งระบบ
- Sanitize ชื่อไฟล์ (ตัด path/control chars/จำกัด 255)
- ถ้า DB insert ล้มเหลว จะลบ object ที่เพิ่งอัปโหลด (compensating delete)

**API**
- `GET /api/v1/documents` (pagination + status filter)
- `POST /api/v1/documents` → `202`
- `GET /api/v1/documents/{id}`
- `GET /api/v1/documents/{id}/status`
- `GET /api/v1/documents/{id}/file` (stream + private cache)
- `DELETE /api/v1/documents/{id}` → `204`

**Ownership / lifecycle**
- ทุก endpoint กรองด้วย `user_id` จาก access token
- เอกสารของคนอื่นตอบ `404 DOCUMENT_NOT_FOUND` (ไม่ยืนยันการมีอยู่)
- Status endpoint ทำ lazy timeout: `queued` > 30 นาที หรือ `processing` > 15 นาที → `failed`
- Delete: ลบ DB ก่อน แล้วลบ object; ถ้าลบ object พลาดจะ log `orphan_object` โดยไม่ rollback
- เอกสารถูกสร้างสถานะ `queued` — ยังไม่ enqueue จนถึง Phase 4

**Tests**
- 15 tests ใน `test_documents.py`
- ครอบคลุม upload, list/detail/status/file, magic bytes, ขนาด, จำนวนหน้า, quota 3 ระดับ, ownership isolation, delete object, filename sanitize, stale timeout, pagination

### 7.4 Frontend Status

- Overview page แสดงสถานะ API/PostgreSQL/Redis/S3 storage
- อัปเดตข้อความ phase เป็น Phase 3 และชี้ Phase 4 เป็นขั้นถัดไป
- **ยังไม่มีหน้า Login/Register หรือ Documents UI** — งานที่ผ่านมาเป็น backend ตาม checklist
- หน้า auth/documents UI จะทำในงาน frontend ของ Phase ถัดไป

---

## 8. Database Schema

### 8.1 `users`

| Column | Type | Notes |
|---|---|---|
| `id` | UUID PK | default `gen_random_uuid()` |
| `name` | VARCHAR(100) | not null |
| `email` | CITEXT | unique, case-insensitive |
| `password_hash` | TEXT | Argon2 |
| `created_at` | TIMESTAMPTZ | default now() |
| `updated_at` | TIMESTAMPTZ | default now(), onupdate now() |

### 8.2 `refresh_tokens`

| Column | Type | Notes |
|---|---|---|
| `id` | UUID PK | default `gen_random_uuid()` |
| `user_id` | UUID FK → users.id | ON DELETE CASCADE |
| `token_hash` | VARCHAR(64) | SHA-256, unique |
| `expires_at` | TIMESTAMPTZ | |
| `revoked_at` | TIMESTAMPTZ NULL | |
| `replaced_by` | UUID NULL | token ใหม่ที่มาแทน |
| `created_at` | TIMESTAMPTZ | default now() |

### 8.3 `documents`

| Column | Type | Notes |
|---|---|---|
| `id` | UUID PK | `gen_random_uuid()` |
| `user_id` | UUID FK → users.id | ON DELETE CASCADE |
| `filename` | VARCHAR(255) | ชื่อที่ sanitize แล้ว |
| `storage_key` | TEXT UNIQUE | `documents/{user_id}/{document_id}.pdf` |
| `status` | VARCHAR(20) | CHECK: queued/processing/completed/failed |
| `page_count` | INTEGER NULL | |
| `file_size` | BIGINT | bytes |
| `mime_type` | VARCHAR(100) | `application/pdf` |
| `error_code` | VARCHAR(50) NULL | |
| `error_message` | TEXT NULL | ข้อความปลอดภัยต่อผู้ใช้ |
| `attempt_count` | INTEGER | default 0 |
| `processing_started_at` | TIMESTAMPTZ NULL | |
| `processed_at` | TIMESTAMPTZ NULL | |
| `created_at` / `updated_at` | TIMESTAMPTZ | |

Indexes: `(user_id, created_at DESC)`, `(status)`

### 8.4 Migration Commands

```powershell
cd C:\Project1

# apply
docker compose exec api alembic upgrade head

# ดู revision ปัจจุบัน
docker compose exec api alembic current

# rollback 1 revision
docker compose exec api alembic downgrade -1

# สร้าง migration ใหม่ (หลังแก้ models)
docker compose exec api alembic revision --autogenerate -m "describe change"
```

> ห้ามแก้ schema ด้วยมือ — ใช้ Alembic เท่านั้น

---

## 9. API Reference

Base path: `/api/v1`

### 9.1 Health

| Method | Endpoint | Success |
|---|---|---|
| GET | `/health` | 200 |
| GET | `/health/ready` | 200 / 503 |

### 9.2 Auth

| Method | Endpoint | Success | หน้าที่ |
|---|---|---|---|
| POST | `/auth/register` | 201 | สมัครสมาชิก |
| POST | `/auth/login` | 200 | login + set refresh cookie |
| POST | `/auth/refresh` | 200 | ออก access token ใหม่ + rotate refresh |
| POST | `/auth/logout` | 204 | revoke refresh token + ลบ cookie |
| GET | `/me` | 200 | ข้อมูลผู้ใช้ปัจจุบัน |

### 9.3 Register

```http
POST /api/v1/auth/register
Content-Type: application/json

{
  "name": "Test User",
  "email": "user@example.com",
  "password": "Password123!"
}
```

Response `201`:

```json
{
  "id": "uuid",
  "name": "Test User",
  "email": "user@example.com",
  "created_at": "2026-12-08T11:00:00Z"
}
```

### 9.4 Login

```http
POST /api/v1/auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "Password123!"
}
```

Response `200` + `Set-Cookie: refresh_token=...; HttpOnly; Path=/api/v1/auth; SameSite=lax`:

```json
{
  "access_token": "eyJ...",
  "token_type": "bearer",
  "expires_in": 900,
  "user": {
    "id": "uuid",
    "name": "Test User",
    "email": "user@example.com",
    "created_at": "2026-12-08T11:00:00Z"
  }
}
```

### 9.5 Me

```http
GET /api/v1/me
Authorization: Bearer <access_token>
```

### 9.6 Refresh

```http
POST /api/v1/auth/refresh
Cookie: refresh_token=<token>
```

- ออก access token ใหม่
- rotate refresh token (ค่าเดิมใช้ไม่ได้อีก)
- ถ้าใช้ token เก่าซ้ำ → `401 REFRESH_TOKEN_REUSED` และ revoke ทั้ง family

### 9.7 Logout

```http
POST /api/v1/auth/logout
Cookie: refresh_token=<token>
```

- revoke token ปัจจุบัน
- ลบ cookie
- ตอบ `204`

### 9.8 Error Envelope

ทุก error ใช้รูปแบบเดียวกัน:

```json
{
  "error": {
    "code": "INVALID_CREDENTIALS",
    "message": "Invalid email or password",
    "details": null
  }
}
```

Error codes ที่มีใน Phase 2–3:

| Code | HTTP | ความหมาย |
|---|---|---|
| `UNAUTHORIZED` | 401 | ไม่มี/ไม่มีสิทธิ์ authentication |
| `INVALID_ACCESS_TOKEN` | 401 | access token ผิดหรือหมดอายุ |
| `INVALID_CREDENTIALS` | 401 | email/password ผิด |
| `INVALID_REFRESH_TOKEN` | 401 | refresh token ไม่ถูกต้อง/หมดอายุ |
| `MISSING_REFRESH_TOKEN` | 401 | ไม่มี refresh cookie |
| `REFRESH_TOKEN_REUSED` | 401 | ใช้ token ที่ถูก revoke แล้ว |
| `SIGNUP_DISABLED` | 403 | ปิดรับสมัคร |
| `EMAIL_ALREADY_REGISTERED` | 409 | email ซ้ำ |
| `RATE_LIMITED` | 429 | เกิน rate limit |
| `VALIDATION_ERROR` | 422 | request body ผิดรูปแบบ |
| `INVALID_FILE_TYPE` | 415 | ไม่ใช่ PDF (content-type หรือ magic bytes) |
| `INVALID_PDF` | 422 | เปิด PDF ไม่ได้/มีรหัสผ่าน |
| `FILE_TOO_LARGE` | 413 | ไฟล์เกินขนาด |
| `TOO_MANY_PAGES` | 422 | หน้าเกิน limit |
| `DAILY_FILE_QUOTA_EXCEEDED` | 429 | เกิน quota ไฟล์/วัน |
| `DAILY_PAGE_QUOTA_EXCEEDED` | 429 | เกิน quota หน้า/วัน |
| `GLOBAL_QUOTA_EXCEEDED` | 429 | เกิน quota ทั้งระบบ/วัน |
| `DOCUMENT_NOT_FOUND` | 404 | ไม่พบหรือไม่ใช่เจ้าของ |
| `STORAGE_ERROR` | 503 | อ่าน/เขียน object storage ไม่ได้ |

### 9.9 Documents

| Method | Endpoint | Success |
|---|---|---|
| GET | `/documents` | 200 |
| POST | `/documents` | 202 |
| GET | `/documents/{id}` | 200 |
| GET | `/documents/{id}/status` | 200 |
| GET | `/documents/{id}/file` | 200 |
| DELETE | `/documents/{id}` | 204 |

**Upload:**

```http
POST /api/v1/documents
Authorization: Bearer <access_token>
Content-Type: multipart/form-data

file=<PDF binary>
```

Response `202`:

```json
{
  "document_id": "uuid",
  "filename": "meeting.pdf",
  "status": "queued",
  "page_count": 12
}
```

- List รองรับ `page`, `page_size` (1–100) และ `status`
- File endpoint ตอบ `Content-Type: application/pdf`, `Content-Disposition: inline`, `Cache-Control: private, no-store`
- Delete ลบ record แล้วลบ object; ถ้า object ลบไม่ได้จะ log `orphan_object`
- เอกสารใหม่เป็น `queued` และจะถูกประมวลผลใน Phase 4

---

## 10. Configuration

ไฟล์หลัก: `C:\Project1\.env` (gitignored)
Template: `C:\Project1\.env.example`

| Variable | ค่า dev | หมายเหตุ |
|---|---|---|
| `APP_ENV` | `development` | |
| `DEBUG` | `true` | |
| `JWT_SECRET` | ต้องตั้งเอง | ≥ 32 bytes |
| `JWT_ALGORITHM` | `HS256` | |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `15` | |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | |
| `COOKIE_SECURE` | `false` | production ต้อง `true` |
| `COOKIE_DOMAIN` | ว่าง | host-only cookie สำหรับ localhost |
| `RATE_LIMIT_LOGIN_PER_MINUTE` | `5` | |
| `RATE_LIMIT_REFRESH_PER_MINUTE` | `10` | |
| `ALLOW_PUBLIC_SIGNUP` | `true` | |
| `FRONTEND_ORIGIN` | `http://localhost:5173` | CORS |
| `DATABASE_URL` | `postgresql+psycopg://...@localhost:5432/documind` | |
| `REDIS_URL` | `redis://localhost:6379/0` | |
| `S3_ENDPOINT_URL` | `http://localhost:9090` | S3Mock |
| `S3_BUCKET` | `documind-files` | |
| `S3_ACCESS_KEY` / `S3_SECRET_KEY` | `s3mock` | dev เท่านั้น |
| `MAX_UPLOAD_SIZE_MB` | `20` | ขนาดไฟล์สูงสุด |
| `MAX_PDF_PAGES` | `100` | จำนวนหน้าสูงสุด |
| `DAILY_FILE_QUOTA` | `10` | ไฟล์/ผู้ใช้/วัน (Asia/Bangkok) |
| `DAILY_PAGE_QUOTA` | `200` | หน้า/ผู้ใช้/วัน |
| `GLOBAL_DAILY_FILE_QUOTA` | `100` | ไฟล์ทั้งระบบ/วัน |
| `PROCESSING_TIMEOUT_MINUTES` | `15` | ใช้ตรวจ stale status |
| `QUEUE_TIMEOUT_MINUTES` | `30` | ใช้ตรวจ stale status |

ภายใน Docker Compose จะ override:
- `DATABASE_URL` → host `postgres`
- `REDIS_URL` → host `redis`
- `S3_ENDPOINT_URL` → host `s3mock`

**ห้าม commit `.env` หรือ secret ใด ๆ**

---

## 11. Testing & Quality

### 11.1 รัน tests

ต้องมี PostgreSQL + Redis + S3Mock จาก Docker ก่อน เพราะ tests เป็น integration tests:

```powershell
cd C:\Project1
docker compose up -d postgres redis s3mock

cd backend
.\.venv\Scripts\python.exe -m pytest -q
```

ผลปัจจุบัน: **29 passed**

### 11.2 Lint / format

```powershell
cd C:\Project1\backend
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
```

### 11.3 Frontend

```powershell
cd C:\Project1\frontend
npm.cmd run build
npm.cmd run lint
```

### 11.4 Test database

- Tests ใช้ DB แยกชื่อ **`documind_test`**
- สร้างอัตโนมัติเมื่อเริ่ม pytest
- ใช้ Redis DB **15**
- ใช้ bucket แยก **`documind-test-files`** (สร้างอัตโนมัติ)
- ล้างข้อมูล (TRUNCATE + FLUSHDB + ลบ object ใน test bucket) ก่อนทุก test
- Drop test DB เมื่อจบ session
- ถ้า pytest crash แล้ว DB ค้าง:

```powershell
docker compose exec -T postgres psql -U postgres -d postgres `
  -c 'DROP DATABASE IF EXISTS documind_test WITH (FORCE);'
```

### 11.5 Known warning

`StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead`

- เป็น warning จาก dependency ปัจจุบัน
- ไม่กระทบการทำงาน
- ไม่ต้องแก้ใน Phase นี้

---

## 12. Docker Workflow

```powershell
cd C:\Project1

# เริ่มทั้งหมด
docker compose up -d

# rebuild หลังแก้ requirements/Dockerfile
docker compose up -d --build

# ดูสถานะ
docker compose ps

# ดู log
docker compose logs -f api
docker compose logs -f worker

# restart เฉพาะ API
docker compose restart api

# หยุดชั่วคราว (container ยังอยู่)
docker compose stop

# หยุด + ลบ container/network (volume ข้อมูลยังอยู่)
docker compose down

# หยุด + ลบข้อมูลทั้งหมด (ระวัง!)
docker compose down -v
```

**Volumes:**
- `documind_postgres_data`
- `documind_redis_data`
- `documind_s3mock_data`

Compose ตั้ง `name: documind` ไว้ ทำให้ชื่อ project/volume คงที่แม้ย้ายโฟลเดอร์

**Dev mounts:**
- `./backend/app` → `/app/app` (hot reload)
- `./backend/alembic` → `/app/alembic`
- `./backend/alembic.ini` → `/app/alembic.ini`

Dockerfile ยัง copy `app`, `alembic`, `alembic.ini` เข้า image สำหรับ production

---

## 13. Important Decisions & Deviations

1. **MinIO → Adobe S3Mock (dev only)**
   - MinIO ลบ public Docker images (`minio/minio`, `minio/mc`) ในปี 2026
   - เปลี่ยนมาใช้ `adobe/s3mock:latest` ซึ่งรองรับ S3 API เดียวกัน
   - Production ยังใช้ Cloudflare R2 หรือ S3 ตามแผน
   - Backend ใช้ path-style S3 (`addressing_style: "path"`)

2. **`.env` ไฟล์เดียวที่ root**
   - Docker Compose และ backend บน host อ่านไฟล์เดียวกัน
   - `config.py` โหลดจาก absolute path ของ repo root

3. **`COOKIE_DOMAIN` ว่างใน dev**
   - ใช้ host-only cookie
   - ป้องกันปัญหา cookie `Domain=localhost` ไม่ถูกส่งโดย client บางตัว
   - Production ค่อยตั้ง domain จริง + `COOKIE_SECURE=true`

4. **Compose project name = `documind`**
   - ทำให้ volume ไม่หายเมื่อย้ายโฟลเดอร์หรือเปลี่ยนชื่อ directory

5. **ย้ายโปรเจกต์จาก OneDrive มาที่ `C:\Project1`**
   - ลดปัญหา file lock / sync กับ `node_modules`, `.venv`, Docker volumes
   - สร้าง venv ใหม่หลังย้าย

6. **Phase 2 และ Phase 3 เป็น backend-only ตาม checklist**
   - หน้า Login/Register และ Documents UI ยังไม่ทำ
   - Frontend UI จะมาในงาน frontend ถัดไป

7. **Rate limiter เป็น fixed window จาก request แรก**
   - key: `ratelimit:{bucket}:{ip}`
   - TTL 60 วินาที
   - ถ้า Redis ล่ม → fail-open (log warning) เพื่อไม่ให้ login ล่มทั้งระบบ

8. **Ownership ตอบ `404` ไม่ใช่ `403`**
   - ป้องกันการยืนยันว่า document ID ของผู้ใช้อื่นมีอยู่จริง
   - Test บังคับพฤติกรรมนี้แล้ว

9. **Quota นับจากเอกสารที่ยังอยู่ในวันนั้น**
   - ใช้ `created_at >= midnight Asia/Bangkok`
   - ลบเอกสารแล้ว quota คืนให้ผู้ใช้ (นับจาก row ที่มีอยู่)
   - ตรวจหลังทราบจำนวนหน้า ตามลำดับในแผน

10. **Upload ยังไม่ enqueue Celery ใน Phase 3**
    - เอกสารถูกสร้างเป็น `queued` เท่านั้น
    - การ enqueue/ประมวลผลเป็นงานของ Phase 4

---

## 14. Known Issues / Gotchas

| ปัญหา | วิธีแก้ |
|---|---|
| Docker daemon ไม่เริ่ม | เปิด `C:\Users\Biscuits\AppData\Local\Programs\DockerDesktop\Docker Desktop.exe` แล้วรอ 1–3 นาที |
| `npm.ps1 cannot be loaded` | ใช้ `npm.cmd` หรือตั้ง `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| Vite แจ้งมี dev server ซ้ำ | `Get-NetTCPConnection -LocalPort 5173 -State Listen` แล้ว `Stop-Process -Id <PID> -Force` |
| pytest error เชื่อม DB/S3 | ต้อง `docker compose up -d postgres redis s3mock` ก่อน |
| อัปโหลดแล้วได้ `STORAGE_ERROR` | ตรวจ `S3_ENDPOINT_URL`, bucket และ S3Mock health |
| `documind_test` ค้าง | drop ด้วยคำสั่งในหัวข้อ 11.4 |
| Cookie ไม่ถูกส่ง | อย่าตั้ง `COOKIE_DOMAIN=localhost` ใน dev — ปล่อยว่าง |
| Git เตือน LF → CRLF | เป็น warning ปกติของ Windows ไม่กระทบ |
| Frontend ไม่แสดง connected | ตรวจ API ที่ 8000 และ `FRONTEND_ORIGIN` |

---

## 15. Next Phase — Phase 4: PDF Processing & AI Summary

### 15.1 Scope ตามแผน

- [ ] Celery worker + Redis ประมวลผลจริงใน Docker
- [ ] Atomic claim + status transition (`queued` → `processing` → `completed`/`failed`)
- [ ] PyMuPDF สกัดข้อความแยกหน้า
- [ ] ตรวจ text layer (ไม่มีข้อความ → `NO_TEXT_LAYER`)
- [ ] Gemini summary + key points (structured output)
- [ ] Pydantic validation + retry policy
- [ ] `summaries` model + migration
- [ ] `GET /documents/{id}/summary` และ `POST /documents/{id}/reprocess`

**เกณฑ์ผ่าน:** อัปโหลด PDF ที่มี text layer แล้วได้ summary + key points จริง
และเอกสารที่ไม่มี text layer ถูก mark เป็น `failed` พร้อม `NO_TEXT_LAYER`

### 15.2 Atomic claim (สำคัญ)

```sql
UPDATE documents
SET status = 'processing',
    processing_started_at = now(),
    attempt_count = attempt_count + 1,
    updated_at = now()
WHERE id = :document_id
  AND status = 'queued'
RETURNING id, storage_key, attempt_count;
```

- ถ้าไม่มี row คืนมา → งานซ้ำ/ถูกยกเลิก → จบแบบ no-op
- ป้องกันการประมวลผลซ้ำเมื่อ Celery ส่งข้อความซ้ำ

### 15.3 Retry policy

| ประเภท | ตัวอย่าง | การจัดการ |
|---|---|---|
| Transient | Gemini 429/5xx, network, storage timeout | `status='queued'`, backoff 30s → 120s → 300s (สูงสุด 3 ครั้ง) |
| Permanent | `NO_TEXT_LAYER`, `INVALID_PDF`, `TOO_MANY_PAGES` | `failed` ทันที ไม่ retry |

- ครบ 3 ครั้งยังไม่สำเร็จ → `failed` + `AI_PROVIDER_ERROR`
- ทุก failure ต้องบันทึก `error_code` และ `error_message`
- `apply_stale_transitions` ที่มีอยู่แล้วจะจัดการ timeout ตอน poll status

### 15.4 ตาราง `summaries` (ตามแผน)

| Column | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `document_id` | UUID FK → documents, UNIQUE | ON DELETE CASCADE |
| `summary` | TEXT | |
| `key_points` | JSONB | array ของ string |
| `model_name` | VARCHAR(100) | เช่น `gemini-2.5-flash` |
| `created_at` / `updated_at` | TIMESTAMPTZ | |

- Summary UPSERT ด้วย `INSERT ... ON CONFLICT (document_id) DO UPDATE`
- v1.0 ไม่เก็บ summary เวอร์ชันเก่า

### 15.5 Endpoints ที่ต้องเพิ่ม

| Method | Endpoint | Success |
|---|---|---|
| GET | `/documents/{id}/summary` | 200 |
| POST | `/documents/{id}/reprocess` | 202 |

Reprocess:
- อนุญาตเฉพาะ `completed` / `failed`; ถ้า `queued`/`processing` → `409 DOCUMENT_BUSY`
- ลบเฉพาะ Task draft (เมื่อมี tasks ใน Phase 5)
- คง Summary เดิมไว้จนกว่าผลใหม่จะสำเร็จ
- รีเซ็ต `attempt_count`, `processing_started_at`, `error_code`, `error_message`
- ตั้ง `status='queued'` แล้ว enqueue

### 15.6 Libraries ที่ต้องเพิ่ม

- `google-genai` (Gemini SDK รุ่นปัจจุบัน)
- ใช้ `pymupdf` ที่ติดตั้งแล้วสำหรับ extract text
- อาจต้องเพิ่ม `tenacity` หรือเขียน retry เองใน Celery task

### 15.7 Implementation order ที่แนะนำ

1. `summaries` model + migration `0003_summaries`
2. `app/services/pdf_service.py` (extract text, ตรวจ text layer)
3. `app/services/gemini_service.py` + Pydantic schema ของผลลัพธ์
4. `app/workers/tasks.py` + atomic claim
5. Enqueue จาก upload (แก้ `document_service.create_document` หรือ endpoint)
6. `GET summary` + `POST reprocess`
7. Tests: mock Gemini, text layer ว่าง, retry, reprocess, busy 409
8. อัปเดต README + Overview UI

> ก่อนเริ่ม Phase 4 ตรวจว่า `GEMINI_API_KEY` ใช้งานได้จริง และ worker container เห็น env ครบ

---

## 16. Command Cheat Sheet

```powershell
# เข้าโปรเจกต์
cd C:\Project1

# เริ่มระบบ
docker compose up -d

# rebuild image
docker compose up -d --build

# migration
docker compose exec api alembic upgrade head
docker compose exec api alembic current

# tests
cd backend
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
cd ..

# frontend
cd frontend
npm.cmd run dev
npm.cmd run build
npm.cmd run lint
cd ..

# health
Invoke-RestMethod http://localhost:8000/api/v1/health/ready

# logs
docker compose logs -f api
docker compose logs -f worker

# หยุด
docker compose down
```

---

## 17. Handoff Checklist

ก่อนเริ่มงานต่อ ให้ตรวจ:

- [ ] Docker Desktop เปิดและ daemon พร้อม
- [ ] `C:\Project1\.env` มีอยู่จริงและมี secret ครบ
- [ ] `docker compose ps` → ทุก service healthy
- [ ] `docker compose exec api alembic current` → `0002_documents (head)`
- [ ] `Invoke-RestMethod http://localhost:8000/api/v1/health/ready` → `ok`
- [ ] `cd backend; .\.venv\Scripts\python.exe -m pytest -q` → 29 passed
- [ ] `cd frontend; npm.cmd run build` → ผ่าน
- [ ] อ่านหัวข้อ 15 (Phase 4 scope) ก่อนเริ่ม

---

## 18. Git History

```text
6f1b4d7 feat: implement phase 3 document upload and storage
a9ce40e docs: add phase 2 handoff document
fab4aaf feat: implement phase 2 authentication
7141210 docs: update project structure root name
f63812a feat: complete phase 1 project setup
```

Branch: `main`
Remote: ไม่มี (local repo)

---

## 19. Security Notes

- ห้าม commit `.env`, secret, API key หรือ PDF ส่วนตัว
- `JWT_SECRET` ต้อง ≥ 32 bytes และเปลี่ยนก่อน deploy
- Production ต้องตั้ง `COOKIE_SECURE=true`
- Access token ฝั่ง frontend ควรเก็บใน memory (React context) — ห้าม localStorage (ตามแผนข้อ 10.2)
- Refresh token อยู่ใน HttpOnly cookie
- ถ้า secret รั่ว ให้ rotate `JWT_SECRET`, `APP_SECRET_KEY`, database password และ S3 credentials
- S3Mock เป็น dev-only ไม่เหมาะกับ production
- Rate limit เป็นการป้องกันพื้นฐาน ไม่ใช่ security layer สมบูรณ์
- ยังไม่มี email verification ใน v1.0

---

## 20. Contact / References

- แผนหลัก: `C:\Users\Biscuits\Downloads\DocuMind_AI_Project_Summary_v1.2.md`
- README: `C:\Project1\README.md`
- Swagger UI: http://localhost:8000/docs
- Frontend: http://localhost:5173

---

**Handoff พร้อมใช้งาน — เริ่ม Phase 4 ได้เลย**
