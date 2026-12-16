# DocuMind AI — Handoff Document

> **Purpose:** ไฟล์นี้สรุปสถานะโปรเจกต์ทั้งหมด เพื่อให้ developer หรือ AI session ใหม่ทำงานต่อได้ทันทีโดยไม่ต้องย้อนอ่านประวัติ conversation
>
> **Last updated:** 2026-12-16
> **Current phase:** Phase 1–9 เสร็จครบ (v1.2) — HEAD `5705bb2` (รายละเอียด Phase 9 อยู่หัวข้อ 19.5)
> **Next:** push ขึ้น GitHub, production deploy + Demo URL, Screenshots/Demo Video, แล้วค่อยเริ่ม v1.3 (ถ้ามี)

---

## 1. TL;DR

| รายการ | สถานะ |
|---|---|
| Project location | `C:\Project1` |
| Git branch | `main` |
| HEAD commit | `5705bb2` — fix(ai): use gemini-3.8-flash and a longer generation timeout |
| Working tree | สะอาด |
| Phase 1 — Project Setup | ✅ เสร็จ |
| Phase 2 — Database & Authentication | ✅ เสร็จ |
| Phase 3 — Document Upload & Storage | ✅ เสร็จ |
| Phase 4 — PDF Processing & AI Summary | ✅ เสร็จ |
| Phase 5 — AI Task Extraction & Task Management | ✅ เสร็จ |
| Phase 6 — Testing, CI, Deployment & Portfolio | ✅ เสร็จ (CI + docs + eval + Frontend UI v1.0 + AI eval ผ่านทุกเกณฑ์ 2026-12-10); เหลือ deploy/demo |
| Phase 7 — v1.1 RAG Chat with PDF (pgvector) | ✅ เสร็จ (chunks + embeddings + chat API + chat UI + 13 tests) |
| Phase 8 — v1.2 Automation Notifications (Celery Beat) | ✅ เสร็จ (notifications table + Beat job + API + UI + 9 tests) |
| Phase 9 — Worker supervisor + AI quota guard | ✅ เสร็จ (quota รายวันใน Redis, หยุด/กลับมาเอง, `/health/ai-quota`, การ์ดใน System health, 9 tests — ดู 19.5) |
| Dev scripts | ✅ `scripts\dev.ps1 start / stop / stop-all / status` (start เปิด API + frontend + supervisor ให้ครบ; ไม่มี autostart ตอน logon by default) |
| Frontend UI v1.2 | ✅ Login/Register, Dashboard, Documents, Detail (PDF viewer + RAG chat), Tasks, Notifications, System health, 404 |
| Backend tests | ✅ 84 passed |
| Coverage | ✅ 92.5% (gate 70%) |
| CI workflow | ✅ `.github/workflows/ci.yml` (มี remote `BiscuitsCaramail/Documind` แล้ว — push หลัง commit นี้เพื่อให้ CI รัน) |
| AI model (2026-12-14) | ✅ `GEMINI_MODEL=gemini-3.8-flash`, `GEMINI_TIMEOUT_SECONDS=120` (3.5-flash ตอบ timeout, 3-flash-preview ค้างกับ responseSchema) |
| AI evaluation | ✅ รันเต็มรอบ 2026-12-10 ผ่านทุกเกณฑ์ (recall 100%, FP 0%, deadline hallucination 0, JSON valid 100%) |
| Ruff lint/format | ✅ ผ่าน |
| Frontend build/lint | ✅ ผ่าน (lint เหลือ warnings จาก React hook rules) |
| Docker services | ✅ API, PostgreSQL, Redis, S3Mock healthy; worker หยุดเพื่อคงเอกสาร demo `queued` |
| Frontend dev server | ✅ รันที่ `http://localhost:5173` (background) |

**เกณฑ์ผ่าน Phase 4 ที่ตรวจแล้ว:**
- Worker รับงานจาก Redis และประมวลผลจริงใน Docker
- Atomic claim ป้องกันการประมวลผลซ้ำ (duplicate delivery = no-op)
- PDF ที่มี text layer → `processing` → (มี key) `completed` + summary
- PDF สแกน/ไม่มี text layer → `failed` + `NO_TEXT_LAYER` โดยไม่เรียก AI
- Transient error → กลับเป็น `queued` พร้อม backoff, ครบ 3 ครั้ง → `failed AI_PROVIDER_ERROR`
- `GET /summary` และ `POST /reprocess` ทำงาน + ownership isolation
- Automated tests ครอบคลุม processing 12 tests
- Live test กับ Gemini จริง (`gemini-3.5-flash`): PDF 3 หน้า → `queued → processing → completed`
  ได้ summary ภาษาไทย + key points 5 ข้อ, `GET /summary` = 200
- Live test PDF สแกน → `failed NO_TEXT_LAYER` โดยไม่เรียก AI
- ลบเอกสารทั้งสองแล้ว object ใน bucket เหลือ 0 รายการ

**เกณฑ์ผ่าน Phase 5 ที่ตรวจแล้ว:**
- Live test กับ Gemini จริง: PDF 2 หน้า → `completed`, summary ภาษาไทย + key points 5 ข้อ
- Task extraction คืน 4 drafts พร้อม priority, source page และ description
- Deadline `2027-03-15` → เก็บเป็น `2027-03-15T16:59:59Z` (23:59:59 Asia/Bangkok)
- วันที่สัมพัทธ์ ("before the next planning meeting", "every Friday") → `due_date = null`
  และต่อท้าย description ด้วย `(ระบุในเอกสาร: "...")`
- `draft → done` ตรง ๆ → `422 INVALID_STATUS_TRANSITION`
- Confirm เดี่ยว → `pending` + `confirmed_at`; bulk confirm 4 drafts → confirmed 4
- Reprocess → draft ชุดใหม่ 4 รายการ (ไม่ทวีคูณ) และ task ที่ยืนยันแล้วยังอยู่
- ลบเอกสาร → draft หาย, task ที่ยืนยันแล้วอยู่ต่อด้วย `document_id = NULL`
- Manual task ด้วยปี พ.ศ. `2569-03-15` → เก็บเป็น `2026-03-15T16:59:59Z`
- Automated tests: task extraction + task management 11 tests (รวมทั้งหมด 52)

---

## 2. Current Runtime State (ณ เวลาที่เขียน)

Docker containers (infrastructure only):

| Service | Container | Status | Port |
|---|---|---|---|
| PostgreSQL | `documind-postgres` | healthy | 5432 |
| Redis | `documind-redis` | healthy | 6379 |
| S3Mock | `documind-s3mock` | healthy | 9090 |

รันบนเครื่อง (host):

| Process | ดูแลโดย | หมายเหตุ |
|---|---|---|
| API (uvicorn) | `scripts\dev.ps1 start` | port 8000 |
| Celery worker + beat | `backend/scripts/worker_supervisor.py` (เปิดโดย `dev.ps1 start`; autostart ตอน logon เป็นทางเลือก) | log ที่ `backend/logs/` |
| Vite dev server | `scripts\dev.ps1 start` | port 5173 |

- **ค่าเริ่มต้นที่ตั้งไว้: ไม่มีอะไรเปิดเองตอน logon** (เครื่องช้า) — ไม่มี shortcut ใน Startup folder และ Docker Desktop AutoStart = False
- `scripts\dev.ps1 start` (หรือ `start_documind.cmd`) เปิดให้ครบในครั้งเดียว: Docker/containers → migration → API + frontend + supervisor
- ถ้าติดตั้ง autostart (`install_autostart.ps1`) supervisor จะเปิดทุกครั้งที่ logon และ **หยุด worker เองเมื่อโควตา AI หมด** แล้วกลับมาในวันถัดไป
- ตอนบูต supervisor จะเปิด Docker Desktop + containers (postgres/redis/s3mock) ให้ถ้ายังไม่ขึ้น
- เปิด/ปิดประจำวันด้วย `scripts\dev.ps1 start | stop | stop-all | status` (ดู README หัวข้อ Daily Use)
- ระหว่างหยุด: อัปโหลด/แชท/reprocess จะได้ `503 AI_QUOTA_EXHAUSTED`; ดูสถานะที่ `GET /api/v1/health/ai-quota`

URLs:
- API: http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- Readiness: http://localhost:8000/api/v1/health/ready
- AI quota: http://localhost:8000/api/v1/health/ai-quota
- Frontend: http://localhost:5173

**Demo account (seed ใน dev DB):** `demo@documind.dev` / `DemoPass123!`

> `docker compose up` แบบเต็มจะรัน api/worker/beat ใน container ด้วย — ใช้อย่างใดอย่างหนึ่งกับ supervisor
> (ถ้าเปิดทั้งคู่ งานไม่ถูกประมวลผลซ้ำเพราะ `claim_document` เป็น atomic)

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

ทางที่ใช้จริงบนเครื่องนี้ (API/worker รันจาก venv):

```powershell
cd C:\Project1
docker compose up -d postgres redis s3mock
docker compose ps

# API
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# worker + beat (ไม่ต้องสั่งเอง: dev.ps1 start เปิด supervisor ให้)
# ถ้าต้องการให้เปิดเองทุก logon ด้วย (ทางเลือก):
.\scripts\install_autostart.ps1
```

ทางเลือกแบบ container ทั้งชุด: `docker compose up -d --build` (แล้วข้าม supervisor)

### 4.5 รัน migration

```powershell
cd C:\Project1\backend
.\.venv\Scripts\python.exe -m alembic upgrade head
```

(ถ้าใช้ API container: `docker compose exec api alembic upgrade head`)

ตรวจสอบ:

```powershell
cd C:\Project1\backend
.\.venv\Scripts\python.exe -m alembic current
# ต้องได้ 0006_notifications (head)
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
│   │   │       ├── chat.py          # sessions + ask (RAG)
│   │   │       ├── documents.py     # upload/list/detail/status/file/delete
│   │   │       ├── health.py        # liveness/readiness
│   │   │       ├── notifications.py # list/unread/mark-read
│   │   │       ├── router.py        # รวม router ทั้งหมด
│   │   │       ├── tasks.py         # task CRUD/confirm/transition
│   │   │       └── users.py         # GET /me
│   │   ├── core\
│   │   │   ├── config.py            # pydantic-settings, อ่าน .env root
│   │   │   ├── errors.py            # AppError + error envelope
│   │   │   ├── logging.py           # JSON logging + request_id
│   │   │   └── security.py          # Argon2, JWT, refresh token hash
│   │   ├── models\
│   │   │   ├── chat_message.py      # chat_messages
│   │   │   ├── chat_session.py      # chat_sessions
│   │   │   ├── document.py          # documents
│   │   │   ├── document_chunk.py    # document_chunks (pgvector 1536)
│   │   │   ├── notification.py      # notifications (dedup task/type/date)
│   │   │   ├── summary.py           # summaries (1:1 กับ document)
│   │   │   ├── task.py              # tasks
│   │   │   ├── user.py              # users
│   │   │   └── refresh_token.py     # refresh_tokens
│   │   ├── schemas\
│   │   │   ├── auth.py
│   │   │   ├── chat.py              # citation/session/ask payloads
│   │   │   ├── document.py
│   │   │   ├── health.py
│   │   │   ├── notification.py      # notification list/read payloads
│   │   │   ├── summary.py
│   │   │   └── task.py
│   │   ├── services\
│   │   │   ├── auth_service.py      # register/login/rotate/revoke
│   │   │   ├── chat_service.py      # session CRUD + ask orchestration
│   │   │   ├── document_processing.py # claim/status/summary upsert
│   │   │   ├── document_service.py  # upload validation, quota, ownership
│   │   │   ├── embedding_service.py # Gemini batchEmbedContents (1536 dims)
│   │   │   ├── gemini_service.py    # REST call + structured output
│   │   │   ├── health_service.py
│   │   │   ├── notification_service.py # due reminders + list/read
│   │   │   ├── pdf_service.py       # PyMuPDF extract + text layer check
│   │   │   ├── rag_service.py       # chunk/embed/search/prompt/answer
│   │   │   ├── rate_limit.py        # Redis fixed-window
│   │   │   ├── task_extraction.py   # Gemini → task drafts
│   │   │   ├── task_service.py      # draft/confirm/transition
│   │   │   └── storage_service.py   # boto3 S3 upload/get/delete
│   │   ├── workers\
│   │   │   ├── celery_app.py        # config + include tasks + beat_schedule
│   │   │   ├── notifications.py     # notifications.generate (daily Beat job)
│   │   │   └── tasks.py             # process_document_task (summary → tasks → embed)
│   │   ├── database.py              # SQLAlchemy engine/session/Base
│   │   └── main.py
│   ├── alembic\
│   │   ├── env.py
│   │   ├── script.py.mako
│   │   └── versions\
│   │       ├── 0001_auth.py
│   │       ├── 0002_documents.py
│   │       ├── 0003_summaries.py
│   │       ├── 0004_tasks.py
│   │       ├── 0005_rag.py          # pgvector + chunks + chat tables
│   │       └── 0006_notifications.py # notifications + unique dedup
│   ├── alembic.ini
│   ├── scripts\
│   │   ├── eval_ai.py
│   │   ├── generate_eval_fixtures.py
│   │   ├── reindex_documents.py     # backfill chunks สำหรับเอกสารเก่า
│   │   └── run_notifications.py     # รัน notification job เอง (idempotent)
│   ├── tests\
│   │   ├── conftest.py              # test DB + Redis + S3 bucket fixtures
│   │   ├── test_auth.py
│   │   ├── test_documents.py
│   │   ├── test_health.py
│   │   ├── test_notifications.py    # due job/list/read/ownership (9 tests)
│   │   ├── test_processing.py
│   │   ├── test_rag.py              # chunking/retrieval/chat (13 tests)
│   │   └── test_tasks.py
│   ├── Dockerfile
│   ├── requirements.txt
│   └── pyproject.toml
├── frontend\
│   ├── src\
│   │   ├── components\              # AppShell, PdfViewer, ChatPanel, TaskCard, dialogs, guards
│   │   ├── context\                 # AuthContext (access token in memory)
│   │   ├── hooks\                   # useHealth, useUnreadNotifications
│   │   ├── lib\                     # errors (รหัส error → ไทย), format (วันที่/ตัวเลข)
│   │   ├── pages\                   # AuthPage, Dashboard, Documents, DocumentDetail, Tasks, Notifications, SystemHealth, NotFound
│   │   ├── services\                # api, auth, chat, documents, tasks, notifications
│   │   ├── types\                   # auth, chat, documents, tasks, notifications
│   │   ├── App.tsx                  # routes + guards
│   │   └── main.tsx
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
- หน้า System health แสดงสถานะ services แบบ real-time (poll ทุก 15 วินาที)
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
- อัปโหลดสำเร็จจะ enqueue `documents.process` ทันที (ถ้า enqueue ไม่ได้ → `failed QUEUE_TIMEOUT`)

**Tests**
- 15 tests ใน `test_documents.py`
- ครอบคลุม upload, list/detail/status/file, magic bytes, ขนาด, จำนวนหน้า, quota 3 ระดับ, ownership isolation, delete object, filename sanitize, stale timeout, pagination

### 7.4 Phase 4 — PDF Processing & AI Summary ✅

**Database**
- `summaries` model + Alembic migration `0003_summaries`
- `UNIQUE(document_id)`, FK → `documents.id ON DELETE CASCADE`
- `key_points` เป็น JSONB (array ของ string)

**Celery worker**
- `process_document_task` (`documents.process`) ลงทะเบียนใน `app.workers.celery_app`
- Atomic claim: `UPDATE ... WHERE status='queued' RETURNING storage_key, attempt_count`
- ถ้า claim ไม่ได้ (งานซ้ำ/ถูกยกเลิก) → no-op
- `task_acks_late=True`, `worker_prefetch_multiplier=1`
- `task_soft_time_limit` / `task_time_limit` ผูกกับ `PROCESSING_TIMEOUT_MINUTES`

**PDF extraction**
- `pdf_service.extract_text` ใช้ PyMuPDF เปิดจาก bytes
- ตรวจ `needs_pass` → `INVALID_PDF`
- ข้อความรวม < `MIN_TEXT_LENGTH` → `NO_TEXT_LAYER`
- สร้าง text พร้อม marker `[Page N]` และตัดที่ `MAX_SUMMARY_CHARS`

**Gemini**
- เรียก REST ตรงด้วย `httpx` (ไม่เพิ่ม SDK) ไปที่ `GEMINI_API_BASE`
- ใช้ `responseMimeType=application/json` + `responseSchema` (summary, key_points)
- Timeout `GEMINI_TIMEOUT_SECONDS`
- Validate ด้วย `SummaryPayload` (Pydantic) — summary ต้องไม่ว่าง, key_points 1–20
- รองรับ response ที่ห่อด้วย ```json หรือมีข้อความล้อม

**Retry policy**
- Transient: Gemini 429/5xx, network, output ผิดรูปแบบ, exception อื่น → กลับเป็น `queued`
- Backoff 30s → 120s → 300s (ตาม `attempt_count`)
- ครบ `MAX_JOB_ATTEMPTS` (3) → `failed` + `AI_PROVIDER_ERROR` (หรือ `STORAGE_ERROR` ถ้าต้นเหตุจาก storage)
- Permanent: `NO_TEXT_LAYER`, `INVALID_PDF`, `TOO_MANY_PAGES` → `failed` ทันที
- Key ว่าง/`replace_me` หรือ Gemini ตอบ 4xx → `AIPermanentError` → `failed AI_PROVIDER_ERROR`

**API**
- `GET /api/v1/documents/{id}/summary` → 200 / `404 SUMMARY_NOT_FOUND`
- `POST /api/v1/documents/{id}/reprocess` → 202
  - อนุญาตเฉพาะ `completed` / `failed`; `queued`/`processing` → `409 DOCUMENT_BUSY`
  - รีเซ็ต attempt/error แล้ว enqueue ใหม่
  - Summary เดิมยังอ่านได้จนกว่าผลใหม่จะสำเร็จ

**Tests**
- 12 tests ใน `test_processing.py`
- ครอบคลุม extract/text layer, Gemini parser, missing key, success + summary,
  permanent failure, retry until max, reprocess update, busy 409, duplicate delivery no-op,
  summary isolation, enqueue failure, stale processing timeout

### 7.5 Phase 5 — AI Task Extraction & Task Management ✅

**Database**
- `tasks` model + Alembic migration `0004_tasks`
- CHECK `priority IN ('low','medium','high')` และ `status IN ('draft','pending','in_progress','done','cancelled')`
- FK `user_id` CASCADE, `document_id` **ON DELETE SET NULL**
- Index `(user_id, status, due_date)` และ `(document_id)`

**Extraction**
- `task_extraction.extract_tasks` เรียก Gemini ด้วย `responseSchema` เดียวกัน (`tasks[]`)
- Prompt ห้ามเดา deadline; วันที่สัมพัทธ์ → `due_date = null` + annotation `(ระบุในเอกสาร: "...")`
- Validate ด้วย `ExtractedTask` / `TaskExtractionPayload` (Pydantic)
- แปลง พ.ศ. → ค.ศ. (2569 → 2026) ทั้ง validator และ `normalize_due_date`
- วันที่เดี่ยว → 23:59:59 Asia/Bangkok → UTC
- บันทึกเป็น `draft` เสมอ (worker) และ replace เฉพาะ draft ของเอกสารตอน reprocess

**Task management**
- `task_service`: list/filter, get, create (pending), confirm, bulk confirm, update, delete
- Transition ตามตารางในแผน; ผิด → `422 INVALID_STATUS_TRANSITION`
- `done` ตั้ง `completed_at`; reopen ล้างค่า
- Ownership ใช้ `404 TASK_NOT_FOUND`
- ลบเอกสาร: ลบ draft ก่อน แล้ว record (task อื่นได้ `document_id = NULL`)

**API**
- `GET /api/v1/documents/{id}/tasks`
- `GET /api/v1/tasks` (`status`, `document_id`, `page`, `page_size`)
- `POST /api/v1/tasks` (201, `pending`)
- `GET /api/v1/tasks/{id}`
- `POST /api/v1/tasks/{id}/confirm`
- `POST /api/v1/tasks/confirm-bulk`
- `PATCH /api/v1/tasks/{id}`
- `DELETE /api/v1/tasks/{id}` (204)

**Tests**
- 11 tests ใน `test_tasks.py`
- ครอบคลุม date normalization, structured output validation, draft creation,
  confirm/bulk, transition rules, reprocess draft cleanup, delete document,
  ownership isolation และ pagination

### 7.6 Frontend Status (UI v1.0 ✅)

**หน้าที่มีแล้ว**

| Route | หน้า | รายละเอียด |
|---|---|---|
| `/login`, `/register` | Auth | validation ฝั่ง client, แสดง error จาก `error.code` เป็นภาษาไทย, redirect กลับหน้าปลายทาง |
| `/` | Dashboard | นับเอกสารตามสถานะ, งานตามสถานะ, กำหนดส่งถัดไป, เอกสารล่าสุด |
| `/documents` | My Documents | drag & drop upload + progress, กรองสถานะ, pagination, ลบ, polling เฉพาะงานที่ยังไม่จบ |
| `/documents/:id` | Document Detail | PDF viewer (pdfjs-dist), summary + key points, drafts confirm/bulk, confirmed list, reprocess/delete |
| `/tasks` | My Tasks | กรองตามสถานะ, สร้าง/แก้ไข/ลบ, transition ตาม backend, confirm draft |
| `/system` | System health | สถานะ FastAPI/PostgreSQL/Redis/S3 (poll 15s) |
| `*` | NotFound | 404 พร้อมลิงก์กลับ Dashboard |

**กติกาสำคัญที่ implement แล้ว**

- `AuthProvider` ครอบทั้ง app; bootstrap ด้วย `POST /auth/refresh` ครั้งเดียวตอนเปิดแอป (กัน StrictMode double-call)
- Access token เก็บใน memory เท่านั้น; refresh token อยู่ใน HttpOnly cookie
- เจอ `401` → refresh single-flight (ทุกคำขอรอ promise เดียว) แล้ว retry ครั้งเดียว; refresh ล้ม → เคลียร์ session
- Poll ทุก 3 วินาทีเฉพาะ `queued`/`processing`; ใช้ `settledStatusRef` กัน invalidate loop
- PDF viewer ใช้ `pdfjs-dist` + worker bundle, fit-width, page nav, zoom 50–300%
- Error ทุกจุด map จาก `error.code` ผ่าน `src/lib/errors.ts`

**ยังไม่มี (ไม่อยู่ใน v1.0)**

- หน้า Settings/Profile
- Real-time updates (ใช้ polling)
- UI สำหรับ AI evaluation หรือ admin quota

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

### 8.4 `summaries`

| Column | Type | Notes |
|---|---|---|
| `id` | UUID PK | `gen_random_uuid()` |
| `document_id` | UUID FK → documents.id | UNIQUE, ON DELETE CASCADE |
| `summary` | TEXT | |
| `key_points` | JSONB | array ของ string, default `[]` |
| `model_name` | VARCHAR(100) | เช่น `gemini-3.5-flash` |
| `created_at` / `updated_at` | TIMESTAMPTZ | |

- 1 เอกสารมี summary ได้ 1 แถว (UPSERT ด้วย `ON CONFLICT (document_id)`)
- v1.0 ไม่เก็บประวัติ summary เวอร์ชันเก่า

### 8.5 `tasks`

| Column | Type | Notes |
|---|---|---|
| `id` | UUID PK | `gen_random_uuid()` |
| `user_id` | UUID FK → users.id | ON DELETE CASCADE |
| `document_id` | UUID FK → documents.id NULL | ON DELETE SET NULL |
| `title` | VARCHAR(255) | |
| `description` | TEXT | default `''` |
| `priority` | VARCHAR(10) | CHECK: low/medium/high, default medium |
| `due_date` | TIMESTAMPTZ NULL | เก็บเป็น UTC (23:59:59 Bangkok) |
| `status` | VARCHAR(20) | CHECK: draft/pending/in_progress/done/cancelled |
| `source_page` | INTEGER NULL | หน้าอ้างอิงจาก PDF |
| `confirmed_at` / `completed_at` | TIMESTAMPTZ NULL | |
| `created_at` / `updated_at` | TIMESTAMPTZ | |

Indexes: `(user_id, status, due_date)`, `(document_id)`; CHECK constraints บน priority/status

### 8.6 `document_chunks`

| Column | Type | Notes |
|---|---|---|
| `id` | UUID PK | `gen_random_uuid()` |
| `document_id` | UUID FK → documents.id | ON DELETE CASCADE |
| `user_id` | UUID FK → users.id | ON DELETE CASCADE |
| `chunk_index` | INTEGER | UNIQUE กับ `document_id` |
| `page_number` | INTEGER | 1-based ใช้ทำ citation |
| `content` | TEXT | ข้อความ chunk (≤ `RAG_CHUNK_SIZE`) |
| `embedding` | `vector(1536)` | pgvector, cosine |
| `created_at` | TIMESTAMPTZ | |

Indexes: `(document_id)`, `(user_id)`, HNSW `embedding vector_cosine_ops`

### 8.7 `chat_sessions`

| Column | Type | Notes |
|---|---|---|
| `id` | UUID PK | `gen_random_uuid()` |
| `user_id` | UUID FK → users.id | ON DELETE CASCADE |
| `document_id` | UUID FK → documents.id | ON DELETE CASCADE |
| `title` | VARCHAR(120) | default `แชทใหม่`, ตั้งจากคำถามแรก |
| `created_at` / `updated_at` | TIMESTAMPTZ | `updated_at` ใช้เรียง session |

Indexes: `(user_id, document_id, updated_at)`, `(document_id)`

### 8.8 `chat_messages`

| Column | Type | Notes |
|---|---|---|
| `id` | UUID PK | `gen_random_uuid()` |
| `session_id` | UUID FK → chat_sessions.id | ON DELETE CASCADE |
| `role` | VARCHAR(10) | CHECK: user/assistant |
| `content` | TEXT | |
| `citations` | JSONB | array ของ citation (chunk_id, page, snippet, similarity) |
| `model_name` | VARCHAR(100) NULL | `NULL` เมื่อตอบว่าไม่พบข้อมูล |
| `created_at` | TIMESTAMPTZ | |

Indexes: `(session_id, created_at)`

### 8.9 `notifications`

| Column | Type | Notes |
|---|---|---|
| `id` | UUID PK | `gen_random_uuid()` |
| `user_id` | UUID FK → users.id | ON DELETE CASCADE |
| `task_id` | UUID FK → tasks.id | ON DELETE CASCADE |
| `type` | VARCHAR(20) | CHECK: due_3d / due_1d / due_today |
| `notify_date` | DATE | วันที่รัน (Asia/Bangkok) ใช้ dedup |
| `title` | VARCHAR(255) | ข้อความหัวข้อภาษาไทย |
| `body` | TEXT | ชื่องาน + วันที่กำหนดส่ง |
| `read_at` | TIMESTAMPTZ NULL | `NULL` = ยังไม่อ่าน |
| `created_at` | TIMESTAMPTZ | |

Indexes: `(user_id, read_at, created_at)`, `(task_id)`
Unique: `(task_id, type, notify_date)` → `uq_notifications_task_type_date`
ใช้ `INSERT … ON CONFLICT DO NOTHING` เพื่อให้ job รันซ้ำในวันเดียวได้โดยไม่สร้างซ้ำ

### 8.10 Migration Commands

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

Error codes ที่มีใน Phase 2–4:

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
| `NO_TEXT_LAYER` | 422 | PDF ไม่มีข้อความให้สกัด |
| `SUMMARY_NOT_FOUND` | 404 | ยังไม่มี summary สำหรับเอกสารนี้ |
| `DOCUMENT_BUSY` | 409 | reprocess ขณะ queued/processing |
| `AI_PROVIDER_ERROR` | 422 | Gemini ล้มเหลวถาวรหรือครบ retry (เก็บใน document) |
| `QUEUE_TIMEOUT` | — | enqueue ไม่สำเร็จ (เก็บใน document) |
| `PROCESSING_TIMEOUT` | — | งานค้างนานเกินกำหนด (เก็บใน document) |

### 9.9 Documents

| Method | Endpoint | Success |
|---|---|---|
| GET | `/documents` | 200 |
| POST | `/documents` | 202 |
| GET | `/documents/{id}` | 200 |
| GET | `/documents/{id}/status` | 200 |
| GET | `/documents/{id}/summary` | 200 |
| POST | `/documents/{id}/reprocess` | 202 |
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
- เอกสารใหม่เป็น `queued` และถูก enqueue ให้ worker ทันที

**Summary response (200):**

```json
{
  "document_id": "uuid",
  "summary": "สรุปเนื้อหา 3-6 ประโยค",
  "key_points": ["ประเด็นที่ 1", "ประเด็นที่ 2"],
  "model_name": "gemini-3.5-flash",
  "created_at": "2026-12-08T12:00:00Z",
  "updated_at": "2026-12-08T12:00:00Z"
}
```

**Reprocess (202):** ใช้ได้เฉพาะ `completed`/`failed`; คืน document ที่ `status=queued`

### 9.10 Tasks

| Method | Endpoint | Success |
|---|---|---|
| GET | `/tasks?status=&document_id=&page=&page_size=` | 200 |
| POST | `/tasks` | 201 (สร้างเป็น `pending` เท่านั้น) |
| GET | `/tasks/{id}` | 200 |
| PATCH | `/tasks/{id}` | 200 (partial update + transition) |
| DELETE | `/tasks/{id}` | 204 |
| POST | `/tasks/{id}/confirm` | 200 (`draft` → `pending`) |
| POST | `/tasks/confirm-bulk` | 200 (`{"task_ids": [...]}`) |

Transition ที่อนุญาต: `draft → pending|cancelled`, `pending → in_progress|done|cancelled`,
`in_progress → done|pending|cancelled`, `done → in_progress`, `cancelled → pending`

### 9.11 Chat (RAG, v1.1)

| Method | Endpoint | Success |
|---|---|---|
| GET | `/chat/sessions?document_id=` | 200 |
| POST | `/chat/sessions` | 201 |
| GET | `/chat/sessions/{id}` | 200 (messages + citations) |
| DELETE | `/chat/sessions/{id}` | 204 |
| POST | `/chat/sessions/{id}/messages` | 201 (`{"content": "..."}`) |

```json
{
  "session": { "id": "uuid", "title": "กำหนดส่ง…", "message_count": 2 },
  "user_message": { "role": "user", "content": "…", "citations": [] },
  "assistant_message": {
    "role": "assistant",
    "content": "ทีม operations ต้องอัปเดต incident runbook ภายในวันที่ 2027-02-01 [1]",
    "citations": [{ "source_number": 1, "page_number": 1, "similarity": 0.7267,
                    "snippet": "Quarterly operations review…", "chunk_id": "uuid" }],
    "model_name": "gemini-3.5-flash"
  }
}
```

Error codes: `409 DOCUMENT_NOT_READY`, `409 DOCUMENT_NOT_INDEXED`,
`404 CHAT_SESSION_NOT_FOUND`, `503 CHAT_AI_UNAVAILABLE`
ถ้าไม่มี chunk ผ่าน threshold จะตอบ `"ไม่พบข้อมูลนี้ในเอกสาร"` โดยไม่เรียก Gemini

### 9.12 Notifications (v1.2)

| Method | Endpoint | Success |
|---|---|---|
| GET | `/notifications?page=&page_size=&unread_only=` | 200 (+ `unread_count`) |
| GET | `/notifications/unread-count` | 200 |
| POST | `/notifications/{id}/read` | 200 (idempotent) |
| POST | `/notifications/read-all` | 200 (`{"updated": n}`) |

Error code: `404 NOTIFICATION_NOT_FOUND`

Job: `notifications.generate` (Celery Beat, ทุกวันตาม `NOTIFICATION_DAILY_HOUR_BANGKOK`)
สร้าง reminder สำหรับ task `pending`/`in_progress` ที่ครบกำหนดอีก 3 วัน, 1 วัน, และวันนี้
โดย `INSERT … ON CONFLICT DO NOTHING` บน unique `(task_id, type, notify_date)`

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
| `PROCESSING_TIMEOUT_MINUTES` | `15` | ใช้ตรวจ stale status + Celery time limit |
| `QUEUE_TIMEOUT_MINUTES` | `30` | ใช้ตรวจ stale status |
| `GEMINI_API_KEY` | ต้องตั้งเอง | ว่าง/`replace_me` → งาน fail `AI_PROVIDER_ERROR` |
| `GEMINI_MODEL` | `gemini-3.5-flash` | |
| `GEMINI_API_BASE` | `https://generativelanguage.googleapis.com/v1beta` | |
| `GEMINI_TIMEOUT_SECONDS` | `60` | |
| `MAX_SUMMARY_CHARS` | `60000` | ตัดข้อความก่อนส่ง AI |
| `MIN_TEXT_LENGTH` | `50` | ต่ำกว่านี้ = `NO_TEXT_LAYER` |
| `MAX_JOB_ATTEMPTS` | `3` | จำนวนครั้งก่อน mark `failed` |
| `EMBEDDING_MODEL` | `gemini-embedding-001` | ล็อก 1536 มิติตาม migration |
| `EMBEDDING_DIMENSION` | `1536` | ต้องตรงกับ `document_chunks.embedding` |
| `RAG_CHUNK_SIZE` | `1000` | ตัวอักษรต่อ chunk |
| `RAG_CHUNK_OVERLAP` | `150` | overlap |
| `RAG_TOP_K` | `6` | จำนวน chunk ที่ดึงมา |
| `RAG_SIMILARITY_THRESHOLD` | `0.60` | cosine ขั้นต่ำ |
| `RAG_MAX_CONTEXT_CHARS` | `12000` | งบ context |
| `RAG_HISTORY_MESSAGES` | `6` | ข้อความล่าสุดที่ใช้ |
| `CHAT_MAX_MESSAGE_CHARS` | `2000` | ความยาวคำถามสูงสุด |
| `NOTIFICATION_DAILY_HOUR_BANGKOK` | `8` | เวลา (ชั่วโมงไทย) ที่ Celery Beat รัน job เตือน |
| `AI_DAILY_GENERATION_LIMIT` | `15` | เพดาน generation (summary/tasks/chat) ต่อวัน ทั้งระบบ |
| `AI_DAILY_EMBEDDING_LIMIT` | `200` | เพดานข้อความ embedding ต่อวัน ทั้งระบบ |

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

ผลปัจจุบัน: **84 passed, coverage 92.5%**

> processing/tasks/rag/notifications tests ใช้ mock Gemini (`monkeypatch`) จึงไม่ต้องใช้ API key จริง
> แต่ live end-to-end ต้องตั้ง `GEMINI_API_KEY` — ทดสอบผ่านแล้วด้วย `gemini-3.5-flash` (2026-12-09/10)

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

# ดูสถานะ (api, worker, beat, postgres, redis, s3mock)
docker compose ps

# ดู log
docker compose logs -f api
docker compose logs -f worker
docker compose logs -f beat

# restart เฉพาะ API / Beat
docker compose restart api
docker compose restart beat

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

**pgvector (v1.1):** service `postgres` ใช้ image `pgvector/pgvector:pg16`
(PostgreSQL 16 + extension `vector`) — migration `0005_rag` รัน
`CREATE EXTENSION IF NOT EXISTS vector` ให้เอง; volume เดิมใช้ต่อได้โดยไม่ต้องลบ
แต่ถ้าเปลี่ยนกลับไป image `postgres:16-alpine` แบบเดิม chat จะพังเพราะไม่มี extension

**Celery Beat (v1.2):** service `beat` รัน `celery beat` และส่งงาน `notifications.generate`
เข้าวันละครั้งตาม `NOTIFICATION_DAILY_HOUR_BANGKOK` (default 08:00 เวลาไทย = 01:00 UTC)
`worker` ต้องรันอยู่ด้วยเพื่อรับงานจากคิว; ถ้าไม่มี beat งานเตือนจะไม่ถูกสร้างอัตโนมัติ
(แต่ยังรันมือได้ด้วย `python scripts/run_notifications.py`)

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

6. **Phase 2–4 เป็น backend-only ตาม checklist**
   - หน้า Login/Register, Documents UI และ Summary polling ยังไม่ทำ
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

10. **Upload enqueue Celery ตั้งแต่ Phase 4**
    - ถ้า enqueue ล้มเหลว จะ mark `failed` + `QUEUE_TIMEOUT` แทนปล่อยค้าง `queued`
    - worker ใช้ atomic claim; duplicate delivery เป็น no-op

11. **ไม่ใช้ Gemini SDK — เรียก REST ด้วย `httpx`**
    - ลด dependency และคุม `responseSchema` ได้ตรง
    - เลือก pin `pymupdf==1.26.7` แทน 2.x เพราะ 2.x ลาก `onnxruntime`/`pymupdf4llm` ที่ไม่จำเป็น

12. **Retry ด้วย Celery `retry` + DB `attempt_count`**
    - backoff 30/120/300 วินาที, สูงสุด `MAX_JOB_ATTEMPTS`
    - permanent error ไม่ retry
    - summary เดิมคงอยู่ระหว่าง reprocess

13. **Worker time limit อิง `PROCESSING_TIMEOUT_MINUTES`**
    - soft limit = 14 นาที, hard limit = 15 นาที
    - ช่วยไม่ให้สถานะ `processing` ค้างเกินที่ status endpoint ยอมรับ

14. **เปลี่ยนโมเดลเป็น `gemini-3.5-flash` (2026-12-09)**
    - `gemini-2.5-flash` ถูกปิดสำหรับผู้ใช้ใหม่ (API ตอบ `404 NOT_FOUND`)
    - ตรวจรายชื่อโมเดลที่ key ใช้ได้ด้วย `GET {GEMINI_API_BASE}/models`
    - ผลทดสอบ: `gemini-3.5-flash`, `3.6-flash`, `3.7-flash`, `3.8-flash` ให้ summary ภาษาไทยถูกต้อง
    - เลือก 3.5-flash เพราะเป็นรุ่น stable และคุณภาพภาษาไทยดี
    - ถ้าเจอ `503 UNAVAILABLE` ถือเป็น transient และ retry policy จัดการให้

15. **PDF preview เปลี่ยนจาก `<iframe>` เป็น `pdfjs-dist`**
    - Chrome PDF viewer ในเบราว์เซอร์ของแอปแสดงพื้นที่ว่าง ไม่สามารถควบคุมได้
    - ใช้ canvas render + worker แยก chunk, fit-width, page nav, zoom 50–300%
    - โหลดเฉพาะหน้า Document Detail ด้วย `React.lazy` + `Suspense`

16. **Notification dedup ใช้ `notify_date` = วันที่รัน (เวลาไทย)**
    - unique `(task_id, type, notify_date)` ทำให้ job รันซ้ำในวันเดียวไม่สร้างซ้ำ
    - `due_date` เก็บเป็น UTC แต่ job แปลงเป็นวันที่ Asia/Bangkok ก่อนเทียบ
      (`timezone('Asia/Bangkok', due_date)::date`) เพื่อกันเคสคร่อมเที่ยงคืน UTC
    - เลือกเฉพาะ task `pending`/`in_progress`; draft/done/cancelled ไม่ถูกเตือน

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
| Gemini `404 model no longer available` | เปลี่ยน `GEMINI_MODEL` เป็นรุ่นที่ `GET /models` คืนมา (ปัจจุบัน `gemini-3.5-flash`) |
| แก้ `.env` แล้วค่าไม่เปลี่ยน | ต้อง `docker compose up -d --force-recreate api worker` (restart ไม่ reload env) |
| Gemini `503 UNAVAILABLE` | เป็น transient — retry policy จัดการเอง หรือรอแล้ว reprocess |
| ไม่มี notification ถูกสร้าง | ตรวจว่า `beat` + `worker` รันอยู่, task เป็น `pending`/`in_progress` และ `due_date` ตรงรอบ 3/1/0 วัน (เวลาไทย) |
| อยากสร้าง notification ย้อนหลัง | รัน `python scripts/run_notifications.py` (สร้างเฉพาะรอบของวันปัจจุบัน) |
| หลังรีสตาร์ทแล้วเอกสารไม่ถูกประมวลผล | ตรวจว่า supervisor รันอยู่ (`Get-CimInstance Win32_Process \| Where-Object { $_.CommandLine -match "worker_supervisor" }`); ถ้าไม่มี รัน `install_autostart.ps1` อีกครั้ง |
| อัปโหลด/แชทได้ `503 AI_QUOTA_EXHAUSTED` | โควตารายวันหมด (ของเราหรือ provider 429) — ระบบหยุดเองและกลับมาหลังเที่ยงคืนไทย; ดู `GET /api/v1/health/ai-quota` |
| อยากให้ worker ทำงานต่อทันทีโดยไม่รอเที่ยงคืน | ตั้งเพดานสูงขึ้นใน `.env` **ก่อน** supervisor อ่านค่า แล้วรัน `install_autostart.ps1 -Remove` + เปิดใหม่ (หรือรอ) — ห้ามแก้ระหว่าง pause เพราะ state อยู่ใน Redis |
| Docker Desktop ไม่เปิดตอน logon | supervisor จะลองเปิดให้เมื่อ Redis/DB ไม่พร้อม; ถ้ายังไม่ขึ้น เปิด Settings → General → "Start Docker Desktop when you sign in" |
| supervisor เปิดซ้ำ / worker ซ้ำ | `install_autostart.ps1` เช็ค process ก่อนเริ่ม; ถ้าค้างให้รันด้วย `-Remove` แล้วติดตั้งใหม่ |

---

## 15. Phase 5 — AI Task Extraction & Task Management (✅ เสร็จแล้ว)

### 15.1 Scope ตามแผน

- [x] Prompt + structured output สำหรับ Action Items
- [x] Date normalization (พ.ศ. → ค.ศ., relative, timezone)
- [x] `tasks` model + migration `0004_tasks`
- [x] Task drafts + confirm / bulk confirm
- [x] Task CRUD + transition rules
- [x] `GET /documents/{id}/tasks`
- [ ] Frontend Task pages + draft review (ยังไม่เริ่ม UI — backend พร้อมแล้ว)

**เกณฑ์ผ่าน:** extraction ผ่านเกณฑ์ข้อ 11.2, draft ไม่ซ้ำหลัง reprocess,
transition ที่ผิดถูก reject ด้วย `422 INVALID_STATUS_TRANSITION`

### 15.2 ตาราง `tasks`

| Field | Type | หมายเหตุ |
|---|---|---|
| `id` | UUID PK | |
| `user_id` | UUID FK → users | ON DELETE CASCADE |
| `document_id` | UUID FK → documents NULL | **ON DELETE SET NULL** |
| `title` | VARCHAR(255) | |
| `description` | TEXT | |
| `priority` | VARCHAR(10) | CHECK `low/medium/high` |
| `due_date` | TIMESTAMPTZ NULL | เก็บ UTC |
| `status` | VARCHAR(20) | CHECK `draft/pending/in_progress/done/cancelled` |
| `source_page` | INTEGER NULL | |
| `confirmed_at` | TIMESTAMPTZ NULL | |
| `completed_at` | TIMESTAMPTZ NULL | |
| `created_at` / `updated_at` | TIMESTAMPTZ | |

Index: `(user_id, status, due_date)`, `(document_id)`

### 15.3 กฎการลบเอกสาร (application-level)

FK ตั้งได้ค่าเดียว จึงต้องแยก logic ใน transaction เดียว:

1. ตรวจ ownership
2. `DELETE FROM tasks WHERE document_id = :id AND status = 'draft'`
3. `DELETE FROM documents WHERE id = :id` (summary CASCADE, task อื่น SET NULL)
4. ลบ object ใน storage
5. ถ้าข้อ 4 ล้มเหลว → log `orphan_object` ไม่ rollback

### 15.4 Date normalization

- AI คืน `YYYY-MM-DD` (ค.ศ.) เท่านั้น
- แปลง พ.ศ. → ค.ศ. (2569 → 2026) ทั้งใน prompt และ validation
- วันที่เดี่ยว → 23:59:59 Asia/Bangkok แล้วเก็บเป็น UTC
- วันที่สัมพัทธ์ ("สัปดาห์หน้า", "สิ้นเดือน") → `due_date = null`
  และต่อท้าย description ด้วย `(ระบุในเอกสาร: "<ข้อความเดิม>")`
- ห้ามเดา deadline; ปีต้องอยู่ในช่วง 2000–2100
- วันที่ในอดีตอนุญาต (frontend แสดงป้าย "เลยกำหนด")

### 15.5 Transition ที่อนุญาต

| จาก | ไปได้ |
|---|---|
| `draft` | `pending` (confirm เท่านั้น), `cancelled` |
| `pending` | `in_progress`, `done`, `cancelled` |
| `in_progress` | `done`, `pending`, `cancelled` |
| `done` | `in_progress` (reopen) |
| `cancelled` | `pending` (reopen) |

- `POST /tasks` สร้างเป็น `pending` เสมอ (client ตั้ง `draft` เองไม่ได้)
- `POST /tasks/{id}/confirm` → `draft` เป็น `pending` + `confirmed_at`
- `done` ตั้ง `completed_at`
- ผิด transition → `422 INVALID_STATUS_TRANSITION`

### 15.6 Endpoints ที่ต้องเพิ่ม

| Method | Endpoint | Success |
|---|---|---|
| GET | `/documents/{id}/tasks` | 200 |
| GET | `/tasks` | 200 |
| POST | `/tasks` | 201 |
| GET | `/tasks/{id}` | 200 |
| POST | `/tasks/{id}/confirm` | 200 |
| POST | `/tasks/confirm-bulk` | 200 |
| PATCH | `/tasks/{id}` | 200 |
| DELETE | `/tasks/{id}` | 204 |

### 15.7 Reprocess flow

- ลบเฉพาะ Task `draft` ของเอกสารนั้นก่อนสร้างชุดใหม่
- Task ที่ `pending` ขึ้นไปต้องไม่หาย
- Summary เดิมคงอยู่จนผลใหม่สำเร็จ
- ต้องมี test ว่า reprocess ไม่สร้าง draft ซ้ำ

### 15.8 Implementation order ที่แนะนำ

1. `tasks` model + migration `0004_tasks`
2. `app/schemas/task.py` + validation วันที่/priority/transition
3. `app/services/task_service.py` (CRUD, confirm, bulk, transition)
4. `app/services/task_extraction.py` (Gemini + structured output + date normalize)
5. ต่อ extraction เข้า `process_document_task` หลัง summary สำเร็จ
6. เพิ่ม router `/tasks` และ `/documents/{id}/tasks`
7. Tests: extraction, date conversion, transition, bulk confirm, reprocess draft cleanup
8. อัปเดต README + Overview UI

> Phase 5 เสร็จแล้ว (backend + live test) — ดูรายละเอียด implementation ในหัวข้อ 15.9

### 15.9 Implementation ที่เสร็จจริง

| ไฟล์ | หน้าที่ |
|---|---|
| `backend/app/models/task.py` | SQLAlchemy model + CHECK priority/status + index |
| `backend/alembic/versions/0004_tasks.py` | migration `0004_tasks` (apply แล้ว) |
| `backend/app/schemas/task.py` | request/response + `normalize_due_date` + พ.ศ. → ค.ศ. |
| `backend/app/services/task_service.py` | CRUD, confirm/bulk, transition, replace draft |
| `backend/app/services/task_extraction.py` | Gemini structured output + prompt สำหรับ Action Items |
| `backend/app/services/gemini_service.py` | แชร์ `request_structured` / `parse_structured` ระหว่าง summary และ tasks |
| `backend/app/api/v1/tasks.py` | `/tasks` router ทั้งหมด |
| `backend/app/api/v1/documents.py` | เพิ่ม `GET /{id}/tasks` |
| `backend/app/workers/tasks.py` | เรียก extraction หลัง summary แล้วบันทึก draft |
| `backend/tests/test_tasks.py` | 11 tests (date, validation, CRUD, transition, reprocess, delete, ownership) |

Worker flow ใหม่: claim → extract text → summary → save summary → extract tasks →
replace draft tasks → `completed`

Reprocess: `reset_for_reprocess` ลบ draft เดิมก่อน enqueue; task ที่ confirmed แล้วไม่ถูกลบ
และ summary เดิมยังอ่านได้จนผลใหม่สำเร็จ

---

## 16. Command Cheat Sheet

```powershell
# เข้าโปรเจกต์
cd C:\Project1

# เริ่มระบบ
powershell -ExecutionPolicy Bypass -File scripts\dev.ps1 start
powershell -ExecutionPolicy Bypass -File scripts\dev.ps1 status
# หรือดับเบิลคลิก start_documind.cmd (เปิด API + frontend + infra + migration)

# ปิดเฉพาะ API + frontend
powershell -ExecutionPolicy Bypass -File scripts\dev.ps1 stop

# ปิดทุกอย่าง (API + frontend + worker/beat + containers)
powershell -ExecutionPolicy Bypass -File scripts\dev.ps1 stop-all
# หรือดับเบิลคลิก stop_documind.cmd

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
Invoke-RestMethod http://localhost:8000/api/v1/health/ai-quota

# worker + beat (host): dev.ps1 start เปิด supervisor ให้อยู่แล้ว
powershell -ExecutionPolicy Bypass -File scripts\dev.ps1 start
# ทางเลือก: ให้เปิดเองตอน logon ด้วย
powershell -ExecutionPolicy Bypass -File backend\scripts\install_autostart.ps1
powershell -ExecutionPolicy Bypass -File backend\scripts\install_autostart.ps1 -Remove
Get-Content backend\logs\supervisor.log -Tail 20
Get-Content backend\logs\worker.log -Tail 20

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
- [ ] `docker compose exec api alembic current` → `0004_tasks (head)`
- [ ] `Invoke-RestMethod http://localhost:8000/api/v1/health/ready` → `ok`
- [ ] `cd backend; .\.venv\Scripts\python.exe -m pytest -q` → 53 passed
- [ ] `cd frontend; npm.cmd run build` → ผ่าน
- [ ] Frontend dev server ที่ `http://localhost:5173` เปิดได้ และ login ด้วย demo account
- [ ] ตั้ง `GEMINI_API_KEY` ใน `.env` — แต่ free tier 20 requests/วัน อาจไม่พอสำหรับ eval เต็มรอบ
- [ ] Phase 6 เหลือ production deploy + Demo URL (ต้องมีบัญชี platform และ credentials)
- [ ] Screenshots + Demo Video (frontend UI พร้อมแล้ว)

---

## 18. Git History

```text
ac8041e feat: build frontend ui v1.0 with auth documents and tasks
5900eac chore: add phase 6 ci coverage ai eval and docs
f109ef8 feat: implement phase 5 task extraction and management
ccb6a4c chore: switch to gemini 3.5 flash and record live phase 4 test
cca9f5b docs: record phase 4 in handoff
00f7f80 feat: implement phase 4 pdf processing and ai summary
6f1b4d7 feat: implement phase 3 document upload and storage
a9ce40e docs: add phase 2 handoff document
fab4aaf feat: implement phase 2 authentication
7141210 docs: update project structure root name
f63812a feat: complete phase 1 project setup
```

Branch: `main`
Remote: ไม่มี (local repo)

---

## 19. Phase 6 — Testing, CI, Deployment & Portfolio (กำลังทำ)

### 19.1 สิ่งที่เสร็จแล้ว

**CI/CD**
- `.github/workflows/ci.yml`
- Backend job: Python 3.12 + service containers `postgres:16`, `redis:7`, `adobe/s3mock`
  → ruff check, ruff format --check, `alembic upgrade head`,
  `pytest -m "not ai" --cov=app --cov-fail-under=70`
- Frontend job: Node 24 → `npm ci`, `npm run lint`, `npm run build`
- Coverage gate ตั้งใน `pyproject.toml` (`[tool.coverage.report] fail_under = 70`)
- ปัจจุบัน: **53 passed, coverage 92.79%**

**AI Evaluation**
- `backend/scripts/generate_eval_fixtures.py` สร้าง PDF 10 ไฟล์ + `tests/fixtures/ai_eval.json`
- `backend/scripts/eval_ai.py` เรียก Gemini จริง (summary + extraction),
  จับคู่กับ ground truth, คำนวณ recall / false positive / deadline hallucination /
  Buddhist year / JSON valid / scanned rejection แล้วเขียน `docs/ai-eval.md`
- ground truth ใช้ `keywords_any` หลายภาษา + fallback ด้วย `due_date`
  เพราะ prompt สั่งให้ AI เขียน title/description เป็นภาษาไทย
- **Quota:** free tier ของ `gemini-3.5-flash` จำกัด 20 requests/วัน
  (summary + extraction = 20 พอดี) — **รันเต็มรอบสำเร็จ 2026-12-10**
  ระหว่างรันมี `429` หนึ่งครั้งที่ `01_simple.pdf` แล้ว retry สำเร็จ (20s)
  ผล: recall 16/16 = 100%, false positive 0, deadline hallucination 0,
  JSON valid 18/18, พ.ศ. 2/2, scanned rejection 1/1

**เอกสาร**
- `docs/architecture.md` — Mermaid system diagram, sequence diagram,
  ER diagram, task lifecycle, security boundaries
- `docs/deployment.md` — production checklist + ขั้นตอน deploy
  (Vercel + Render + Neon + Upstash + R2) + smoke test + rollback
- `docs/ai-eval.md` — วิธีรัน, fixtures, เกณฑ์ผ่าน, สถานะผลล่าสุด
- README อัปเดตเป็น Phase 6 + badges + Documentation/AI Evaluation sections

### 19.2 ยังค้าง

- [ ] Production deploy จริง + Demo URL (ต้องมีบัญชี/credentials ของ platform)
- [x] รัน AI eval เต็มรอบหลัง quota reset แล้วเติมตัวเลขใน README/`docs/ai-eval.md` (2026-12-10 ผ่านทุกเกณฑ์)
- [x] Screenshots UI v1.2 (2026-12-16 — 9 ภาพใน `docs/screenshots/`, ใส่ใน README แล้ว)
- [ ] Demo Video
- [x] Push ขึ้น GitHub + CI เขียว (2026-12-16, HEAD `db21007`; แก้ CI 2 จุด: ใช้ image `pgvector/pgvector:pg16` และตั้ง `GEMINI_API_KEY` dummy ที่ไม่ใช่ `replace_me`)

### 19.3 Frontend UI v1.0 (เสร็จ 2026-12-09)

- Commit `ac8041e` — Login/Register, Dashboard, Documents, DocumentDetail (pdfjs PDF viewer),
  Tasks, System health, NotFound
- เพิ่ม `pdfjs-dist@6.5.438`; worker ถูกแยกเป็น chunk (lazy load เฉพาะหน้า Detail)
- Build: ~401 kB main + 448 kB PdfViewer chunk + 1.27 MB worker (gzip ~118/135 kB)
- Lint ผ่านโดยเหลือ warnings `set-state-in-effect` และ `only-export-components` (ไม่ block build)
- ทดสอบ browser จริงครบ: login, refresh คง session, upload validation, create/edit/delete task,
  transition, draft confirm, failed doc error, queued doc polling, filters, logout, 404, system health

### 19.4 Phase 8 — v1.2 Automation Notifications (เสร็จ 2026-12-10)

- `notifications` model + migration `0006_notifications` + unique `(task_id, type, notify_date)`
- `notification_service.generate_due_notifications` เลือก task `pending`/`in_progress`
  ที่ครบกำหนดอีก 3/1/0 วัน (แปลง due_date เป็นวันที่ Asia/Bangkok) และ insert แบบ
  `ON CONFLICT DO NOTHING`; คืน `{created, skipped, date}`
- Celery task `notifications.generate` + `beat_schedule` รันวันละครั้งตาม
  `NOTIFICATION_DAILY_HOUR_BANGKOK` (default 08:00 เวลาไทย = 01:00 UTC)
- API: list (+unread filter), unread-count, mark read, mark all read
- Frontend: หน้า `/notifications`, badge บนเมนู, mark read/all, ลิงก์ไปงาน
- Docker Compose เพิ่ม service `beat`
- Tests 9 ตัว: 3/1/0 วัน, Bangkok boundary, idempotent run, list/filter, unread,
  mark read/all, ownership, cascade, Beat schedule
- Live: รัน `scripts/run_notifications.py` สองครั้ง → `created=2` แล้ว `created=0 skipped=2`;
  UI แสดง 2 รายการ, badge, mark read/all ทำงาน

### 19.5 Phase 9 — Worker Autostart + AI Quota Guard (เสร็จ 2026-12-11)

ปัญหา: worker เป็น process ชั่วคราว ปิดเครื่องแล้วหาย และ Gemini free tier มีเพดานต่อวัน
ถ้าปล่อยให้ยิงต่อจะเจอ 429 และงาน fail ค้าง

สิ่งที่ทำ:

- `app/services/quota_service.py` — budget รายวันใน Redis แยก `generation` / `embedding`
  - key ต่อวันตามเวลาไทย, TTL ถึงเที่ยงคืน, `consume()` นับก่อนยิงทุกครั้ง
  - ชนเพดาน → set pause key + marker แล้ว raise `AppError("AI_QUOTA_EXHAUSTED", 503)`
  - provider ตอบ 429 → `trip("provider_429")` ทันที (กัน quota จริงหมด)
  - Redis ล่ม → fail-open (ระบบไม่ล่มทั้งระบบ)
- นับใน `gemini_service.request_structured` (1 ครั้ง/คำขอ) และ
  `embedding_service._embed_batch` (นับตามจำนวนข้อความ)
- `workers/tasks.py`: ถ้าเจอ quota กลางทาง → `release_for_quota` (กลับเป็น `queued`,
  `attempt_count=0`, ไม่ถือเป็น retry) แล้วจบงาน; ถ้า paused ตั้งแต่ต้น → ไม่ claim เอกสาร
- `document_service.apply_stale_transitions`: ระหว่าง pause ไม่ตัดสิน `QUEUE_TIMEOUT`
  (ใช้ `updated_at` เป็นฐานเวลา)
- `POST /documents` ตอบ `503 AI_QUOTA_EXHAUSTED` เมื่อ paused (ไม่รับไฟล์ที่ประมวลผลไม่ได้)
- `GET /api/v1/health/ai-quota` + หน้า System health แสดงแถบโควตา/เวลากลับมาทำงาน
- `scripts/worker_supervisor.py` — poll ทุก 20 วิ
  - paused → หยุด worker, คืนเอกสาร `processing` ที่ค้างเป็น `queued`
  - วันใหม่ (marker ของเมื่อวาน) → ตั้ง `updated_at` ใหม่ + `send_task` เข้าคิว + `clear_pause`
  - infra ยังไม่พร้อม (บูตเครื่อง) → รอ + ลองเปิด Docker Desktop (ทุก 5 นาที)
  - beat ไม่เรียก AI จึงรันต่อได้แม้ worker หยุด
- `scripts/install_autostart.ps1` — สร้าง shortcut ใน Startup folder (ไม่ต้องสิทธิ์ admin)
  เพราะ `schtasks /Create` ถูกปฏิเสธในเครื่องนี้; มี `-Remove`
- Tests 9 ตัว (`tests/test_quota.py`): counter, limit→pause, เปลี่ยนวัน, endpoint,
  upload ถูกบล็อก, worker ข้ามงาน, quota กลางทาง, queue timeout เลื่อน, chat ถูกบล็อก
  → รวม 84 passed / coverage 92.5%

Live verification:
- ติดตั้ง shortcut → supervisor + worker + beat ขึ้น (`worker@documind ready`)
- `quota_service.trip("manual_test")` → ภายใน 20 วิ supervisor หยุด worker, beat ยังอยู่
- `clear_pause()` → รอบถัดไป worker กลับมา ready เอง
- หมายเหตุ: ใช้ `pythonw.exe` จึงไม่มี console; ดู log อย่างเดียว
- **ปรับภายหลัง (2026-12-11):** ผู้ใช้แจ้งว่าเครื่องช้า จึง **ถอด autostart ออก** (ไม่มี shortcut ใน Startup แล้ว,
  Docker Desktop AutoStart = False) และให้ `scripts\dev.ps1 start` เป็นตัวเปิด supervisor เอง
  — `start` = Docker/containers → migration → API + frontend + supervisor; `stop` = API + frontend
  เท่านั้น (worker ยังทำงาน); `stop-all` = ปิดหมด และไม่มีอะไรเด้งกลับจนกว่าจะสั่ง `start`
  ถ้าอยากได้ autostart คืน ให้รัน `install_autostart.ps1` (ยังใช้งานได้เหมือนเดิม)
- **อัปเดต 2026-12-14:** `gemini-3.5-flash` ตอบไม่ทัน (read timeout 60 วิ → `AITransientError` → `503 CHAT_AI_UNAVAILABLE`)
  และ `gemini-3-flash-preview` ค้างเมื่อส่ง `responseSchema` → เปลี่ยน `GEMINI_MODEL=gemini-3.8-flash`
  (schema ทำงาน, ~13-56 วิต่อคำขอ) และเพิ่ม `GEMINI_TIMEOUT_SECONDS=120`; chat ทดสอบจริงได้คำตอบพร้อม citation 3 แหล่ง

- **อัปเดต 2026-12-16:**
  - push ขึ้น `origin/main` (9 commits ที่ค้าง + commit แก้ CI/docs), CI เขียวแล้ว
  - แก้ badge ใน README ให้ชี้ repo จริง + อัปเดต HANDOFF หัวข้อสถานะ
  - reprocess `ใบเสนอราคาโครงการใหม่.pdf` (`QUEUE_TIMEOUT` เดิม) → `completed` ด้วย `gemini-3.8-flash`
  - เก็บ Screenshots UI v1.2 9 ภาพ (`docs/screenshots/01-dashboard.png` … `09-ai-quota.png`) และเพิ่มหัวข้อ Screenshot ใน README
  - อัปเดต README/docs/deployment.md ให้ตรงกับโมเดล `gemini-3.8-flash` + timeout 120 วิ

### 19.6 คำสั่งที่เกี่ยวข้อง

```powershell
# tests + coverage
cd C:\Project1\backend
.\.venv\Scripts\python.exe -m pytest -m "not ai" --cov=app --cov-report=term-missing

# สร้าง fixtures ใหม่ (ต้องมีฟอนต์ไทยใน Windows)
.\.venv\Scripts\python.exe scripts\generate_eval_fixtures.py

# AI evaluation (กิน quota 2 calls/ไฟล์)
.\.venv\Scripts\python.exe scripts\eval_ai.py --write-doc
```

---

## 20. Security Notes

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

## 21. Contact / References

- แผนหลัก: `C:\Users\Biscuits\Downloads\DocuMind_AI_Project_Summary_v1.2.md`
- README: `C:\Project1\README.md`
- Swagger UI: http://localhost:8000/docs
- Frontend: http://localhost:5173

---

**Handoff พร้อมใช้งาน — Phase 1–9 เสร็จครบ, push GitHub + CI เขียว + Screenshots เสร็จแล้ว เหลือ deploy + Demo URL (รอ credentials) และ Demo Video**
