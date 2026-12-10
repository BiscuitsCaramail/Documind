# DocuMind AI

[![CI](https://github.com/<user>/<repo>/actions/workflows/ci.yml/badge.svg)](https://github.com/<user>/<repo>/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-blue)
![React](https://img.shields.io/badge/React-19-61dafb)
![FastAPI](https://img.shields.io/badge/FastAPI-0.165-009688)

**Intelligent Document & Task Automation Platform** — อ่าน สรุป และเปลี่ยนเอกสาร PDF ให้เป็นงานที่ต้องทำ

> สถานะปัจจุบัน: **Phase 6 — Testing, CI, Deployment & Portfolio**
> ขอบเขตหลัก: Full Stack Portfolio + AI Automation (v1.0)

---

## Overview

DocuMind AI ช่วยผู้ใช้จัดการเอกสาร PDF ที่มีข้อความจำนวนมาก โดยใช้ AI อ่านและสรุปเนื้อหา ดึง Action Items และเสนอเป็น Task Draft ให้ผู้ใช้ตรวจสอบก่อนยืนยัน

**ปัญหาที่แก้:** ผู้ใช้เสียเวลาอ่านรายงานประชุม เอกสารงาน และเอกสารการเรียนเพื่อค้นหาสิ่งที่ต้องทำ ระบบจึงสรุปประเด็นสำคัญและแปลงสิ่งที่ต้องดำเนินการเป็น Task ที่จัดการต่อได้

### ขอบเขต v1.0

- PDF ที่มี Text Layer เท่านั้น (ไม่ทำ OCR)
- ไฟล์ไม่เกิน 20 MB และไม่เกิน 100 หน้า (ปรับได้ผ่าน env)
- ภาษาไทยและอังกฤษ
- Summary + Key Points, Action Items, Task Draft review, Task management
- ประมวลผลเบื้องหลังด้วย Celery + Redis

---

## Current Status — Phase 6

| รายการ | สถานะ |
|---|---|
| Git repository + โครงสร้างโปรเจกต์ | ✅ |
| FastAPI + `/api/v1/health` + `/api/v1/health/ready` | ✅ |
| PostgreSQL 16, Redis 7, S3-compatible storage ผ่าน Docker Compose | ✅ |
| Dockerfile เดียวใช้ทั้ง API และ Worker | ✅ |
| React + TypeScript + Tailwind CSS + Router + TanStack Query | ✅ |
| หน้า System health แสดงสถานะ services แบบ real-time (poll 15s) | ✅ |
| `.env.example`, `.gitignore`, `.dockerignore`, README | ✅ |
| SQLAlchemy models: `users`, `refresh_tokens` | ✅ |
| Alembic migration แรก (`0001_auth`) | ✅ |
| Register / Login / Refresh / Logout / Me | ✅ |
| Argon2 + JWT + HttpOnly refresh cookie + rotation | ✅ |
| Refresh token reuse detection (revoke ทั้ง family) | ✅ |
| Rate limit ด้วย Redis: login 5/นาที, refresh 10/นาที ต่อ IP | ✅ |
| Automated tests: auth flow + rate limit (14 tests) | ✅ |
| Model `documents` + Alembic migration (`0002_documents`) | ✅ |
| อัปโหลด PDF: magic bytes, ขนาด, จำนวนหน้า, quota รายวัน | ✅ |
| List / Detail / Status / File / Delete + ownership checks | ✅ |
| เก็บไฟล์ใน S3 และลบ object จริงเมื่อลบเอกสาร | ✅ |
| Automated tests: document upload/storage (15 tests) | ✅ |
| Model `summaries` + Alembic migration (`0003_summaries`) | ✅ |
| Celery worker + atomic claim (`queued` → `processing` → `completed`/`failed`) | ✅ |
| PyMuPDF extract แยกหน้า + ตรวจ text layer (`NO_TEXT_LAYER`) | ✅ |
| Gemini structured summary + key points + Pydantic validation | ✅ |
| Retry policy (transient 30s → 120s → 300s, ไม่ retry permanent error) | ✅ |
| `GET /documents/{id}/summary` + `POST /documents/{id}/reprocess` | ✅ |
| Automated tests: PDF processing + summary (12 tests) | ✅ |
| Model `tasks` + Alembic migration (`0004_tasks`) | ✅ |
| Gemini task extraction + Pydantic validation + date normalization (พ.ศ., relative, timezone) | ✅ |
| Task drafts จาก worker, replace เฉพาะ draft ตอน reprocess | ✅ |
| Task CRUD, filter, confirm / bulk confirm, transition rules | ✅ |
| `GET /documents/{id}/tasks` + ownership isolation | ✅ |
| Automated tests: task extraction + task management (11 tests) | ✅ |
| Coverage report + gate ≥ 70% (`pytest-cov`, 92.8%) | ✅ |
| GitHub Actions CI: backend lint/tests/coverage + frontend lint/build | ✅ |
| AI evaluation fixtures 10 ไฟล์ + `scripts/eval_ai.py` | ✅ (ผ่านเกณฑ์ทุกตัว 2026-12-10) |
| Architecture + ER diagram (`docs/architecture.md`) | ✅ |
| Deployment guide + production checklist (`docs/deployment.md`) | ✅ |
| Frontend UI v1.0: Login/Register, Dashboard, Documents, Detail, Tasks, System health | ✅ |
| PDF viewer ด้วย `pdfjs-dist` (page nav + zoom + fit width) | ✅ |
| Protected routes + refresh single-flight + access token ใน memory | ✅ |
| Production deploy + Demo URL | ⏳ รอ credentials/บัญชี platform |

**เกณฑ์ผ่าน Phase 1:** `docker compose up` แล้ว `/api/v1/health/ready` ตอบ `200` และ Frontend แสดงสถานะ connected — **ผ่านแล้ว**

**เกณฑ์ผ่าน Phase 2:** auth tests ผ่านทั้งหมด, login ผิด 6 ครั้งได้ `429`, refresh ใช้ซ้ำไม่ได้ — **ผ่านแล้ว**

**เกณฑ์ผ่าน Phase 3:** อัปโหลด/ดู/ลบได้, object หายจริงหลังลบ, ownership แยกผู้ใช้ชัดเจน — **ผ่านแล้ว**

**เกณฑ์ผ่าน Phase 4:** PDF ปกติ → `completed` + summary, PDF สแกน → `failed` + `NO_TEXT_LAYER`, worker timeout → สถานะไม่ค้าง — **ผ่านแล้ว** (live test ด้วย `gemini-3.5-flash`: PDF 3 หน้า → `completed` + summary ภาษาไทย, PDF สแกน → `NO_TEXT_LAYER`)

**เกณฑ์ผ่าน Phase 5:** extraction ผ่านเกณฑ์ข้อ 11.2, draft ไม่ซ้ำหลัง reprocess, transition ที่ผิดถูก reject — **ผ่านแล้ว** (live test: PDF 2 หน้า → `completed`, ได้ 4 task drafts, due date 2027-03-15 → `16:59:59Z`, `draft → done` = `422 INVALID_STATUS_TRANSITION`, reprocess ได้ draft ชุดใหม่ 4 รายการโดยไม่ทวีคูณ และ task ที่ยืนยันแล้วยังอยู่)

**เกณฑ์ผ่าน Phase 6:** tests ครบ + coverage ≥ 70%, CI เขียว, AI eval ผ่านเกณฑ์, เอกสาร architecture/ER/deployment ครบ — **ผ่านแล้ว** (tests 53 passed / coverage 92.8%, CI เขียว, AI eval รันเต็มรอบ 2026-12-10 ผ่านทุกเกณฑ์: recall 100%, false positive 0%, deadline hallucination 0, JSON valid 100% — ดู [docs/ai-eval.md](docs/ai-eval.md))
ส่วน Frontend UI v1.0 และ production deploy + Demo URL: UI เสร็จแล้ว; deploy **รอเลือก platform และ credentials** (ดู [docs/deployment.md](docs/deployment.md))

---

## Documentation

| เอกสาร | เนื้อหา |
|---|---|
| [docs/architecture.md](docs/architecture.md) | System architecture, sequence diagram, ER diagram, task lifecycle |
| [docs/ai-eval.md](docs/ai-eval.md) | ผลประเมินคุณภาพ AI จาก fixtures 10 ไฟล์ |
| [docs/deployment.md](docs/deployment.md) | Production checklist และขั้นตอน deploy |
| [HANDOFF.md](HANDOFF.md) | บันทึกการทำงานและเกณฑ์ผ่านแต่ละ Phase |

---

## Frontend UI v1.0

| Route | หน้า | ความสามารถ |
|---|---|---|
| `/login`, `/register` | Auth | validation, แสดง error จาก `error.code` เป็นภาษาไทย |
| `/` | Dashboard | นับเอกสาร/งาน, กำหนดส่งถัดไป, เอกสารล่าสุด |
| `/documents` | My Documents | อัปโหลด PDF (drag & drop + progress), กรองสถานะ, แบ่งหน้า, ลบ |
| `/documents/:id` | Document Detail | PDF viewer, summary + key points, task drafts (confirm/bulk), confirmed tasks, reprocess/delete |
| `/tasks` | My Tasks | กรองตามสถานะ, สร้าง/แก้ไข/ลบ, เปลี่ยนสถานะ, confirm draft |
| `/system` | System health | สถานะ API/PostgreSQL/Redis/S3 (poll 15s) |
| `*` | Not Found | 404 |

**กฎการเรียก API ฝั่ง frontend**

- TanStack Query จัดการ server state และ cache invalidation
- Access token เก็บใน memory (React context) ไม่เขียนลง `localStorage`
- เจอ `401` → refresh แบบ single-flight (คำขอพร้อมกันรอ promise เดียว) แล้ว retry ครั้งเดียว
- Poll ทุก 3 วินาทีเฉพาะเอกสารสถานะ `queued` / `processing` และหยุดเมื่อจบ
- ข้อความ error map จาก `error.code` เป็นภาษาไทย (`src/lib/errors.ts`)
- PDF preview ใช้ `pdfjs-dist` บน canvas (ไม่พึ่ง PDF plugin ของเบราว์เซอร์)

---

## AI Evaluation

ประเมินกับ fixtures สังเคราะห์ 10 ไฟล์ (ปกติ, หลายหน้า, มี action items, ไม่มี deadline,
ไม่มี action, สแกน, ยาวเกิน context, พ.ศ., วันที่สัมพัทธ์, ไทยผสมอังกฤษ)
ด้วย `backend/scripts/eval_ai.py` และ Gemini จริง

| Metric | Target | Result |
|---|---|---|
| Action item recall | ≥ 80% | **100%** (16/16) |
| False positive rate | ≤ 10% | **0%** (0/16) |
| Deadline hallucinations | 0 | **0** |
| Structured JSON valid | 100% | **100%** (18/18) |
| Buddhist year conversion | 100% | **100%** (2/2) |
| Scanned PDF rejection | 100% | **100%** (1/1) |

> รันเต็มรอบเมื่อ 2026-12-10 ด้วย `gemini-3.5-flash` — ผ่านเกณฑ์ทุกตัว
> (ระหว่างรันมี 429 หนึ่งครั้งที่ fixture 01 แล้ว retry สำเร็จ)
> per-fixture results อยู่ใน [docs/ai-eval.md](docs/ai-eval.md) และ `tmp/ai_eval_result.json`

---

## Tech Stack

| ส่วน | เทคโนโลยี |
|---|---|
| Frontend | React 19 + TypeScript + Vite |
| Styling | Tailwind CSS v4 |
| Routing / Server state | React Router + TanStack Query |
| PDF viewer | pdfjs-dist (canvas, worker bundle) |
| Backend | Python 3.12 + FastAPI |
| Validation | Pydantic v2 / pydantic-settings |
| ORM / Migration | SQLAlchemy 2.0 (sync) + Alembic |
| Database | PostgreSQL 16 |
| Auth | Argon2 (pwdlib) + JWT (PyJWT) + HttpOnly refresh cookie |
| AI | Google Gemini API (Phase 4–5) |
| PDF | PyMuPDF |
| Background jobs | Celery + Redis |
| Object storage | S3Mock (dev) / Cloudflare R2 หรือ S3 (prod) |
| Containers | Docker Compose |
| Testing | Pytest + httpx |

---

## Architecture (Phase 6)

ภาพรวมแบบ Mermaid (system, sequence, ER, task lifecycle) อยู่ใน
[docs/architecture.md](docs/architecture.md)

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
│  /documents · /summary      │
│  /tasks                     │
└───┬───────────┬─────────────┘
    │           │
    │           ├──────────────► PostgreSQL 16
    │           │
    │           ├──────────────► Redis 7 ◄──── Celery Worker
    │           │                                 │
    │           └──────────────► S3Mock / R2       ├─ PyMuPDF extract
    │                            (bucket: PDF)     ├─ Gemini summary
    │                                              └─ Gemini task extraction
    │
    └── readiness checks ยิงจริงทั้ง 3 บริการ
```

ไฟล์ PDF จะถูกเก็บนอก webroot และเข้าถึงผ่าน endpoint ที่ตรวจ ownership เท่านั้น
Worker เป็นผู้ดาวน์โหลดไฟล์จาก S3, สกัดข้อความ, เรียก Gemini และบันทึก summary + task drafts

---

## Quick Start (Windows PowerShell)

### 1. สิ่งที่ต้องมี

- Git
- Node.js 20+ (ทดสอบด้วย Node 24)
- Python 3.12
- Docker Desktop (เปิดอยู่)

### 2. เตรียม environment

```powershell
Copy-Item .env.example .env
```

`.env` อยู่ที่ root และถูกใช้ทั้งโดย Docker Compose และ Backend ที่รันบนเครื่อง
ค่าเริ่มต้นใช้สำหรับ development เท่านั้น — ก่อน deploy ต้องเปลี่ยน `JWT_SECRET`, `APP_SECRET_KEY`, database password และ S3 credentials

> **หมายเหตุเรื่อง MinIO:** MinIO ลบ public Docker images (`minio/minio`, `minio/mc`) ออกในปี 2026 จึงเปลี่ยน development storage เป็น **Adobe S3Mock** ซึ่งใช้ S3 API เดียวกัน โค้ด backend ไม่ผูกกับผู้ให้บริการ และ production ยังใช้ Cloudflare R2/S3 ตามแผน

### 3. เปิด infrastructure + API + Worker

```powershell
docker compose up -d --build
docker compose ps

# สร้าง/อัปเดตตารางฐานข้อมูล (ทำครั้งแรก และทุกครั้งที่มี migration ใหม่)
docker compose exec api alembic upgrade head
```

บริการที่เปิด:

| Service | URL / Port |
|---|---|
| API | http://localhost:8000 |
| Swagger UI | http://localhost:8000/docs |
| Liveness | http://localhost:8000/api/v1/health |
| Readiness | http://localhost:8000/api/v1/health/ready |
| PostgreSQL | localhost:5432 |
| Redis | localhost:6379 |
| S3Mock (S3 API) | http://localhost:9090 |
| S3Mock health | http://localhost:9090/favicon.ico |

### 4. เปิด Frontend

```powershell
cd frontend
npm install
npm run dev
```

เปิด http://localhost:5173 — ระบบจะพาไปหน้า Login (ถ้ายังไม่เข้าสู่ระบบ)
หรือ Dashboard (ถ้ามี refresh cookie อยู่แล้ว) ดูสถานะ backend ได้ที่หน้า System health

### 5. หยุดระบบ

```powershell
docker compose down          # หยุด containers, เก็บข้อมูล
docker compose down -v       # หยุดและลบ volumes ทั้งหมด (ข้อมูลหาย)
```

---

## Backend Development (ไม่ใช้ Docker สำหรับ API)

Infrastructure ยังรันใน Docker แต่ API รันบนเครื่องเพื่อ debug ได้:

```powershell
docker compose up -d postgres redis s3mock

cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Backend อ่าน `.env` จาก root โดยอัตโนมัติ (ดู `backend/app/core/config.py`)

---

## Environment Variables

รายการทั้งหมดอยู่ใน [`.env.example`](.env.example) ตัวแปรสำคัญ:

| ตัวแปร | ค่าเริ่มต้น (dev) | หน้าที่ |
|---|---|---|
| `DATABASE_URL` | `postgresql+psycopg://postgres:postgres@localhost:5432/documind` | เชื่อม PostgreSQL |
| `REDIS_URL` | `redis://localhost:6379/0` | Celery broker / cache |
| `S3_ENDPOINT_URL` | `http://localhost:9090` | S3Mock endpoint (dev) |
| `S3_BUCKET` | `documind-files` | Bucket เก็บ PDF |
| `JWT_SECRET` | ต้องตั้งเอง ≥ 32 bytes | ลงนาม JWT |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `15` | อายุ access token |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | อายุ refresh token |
| `COOKIE_SECURE` | `false` (dev) | บังคับ HTTPS สำหรับ cookie |
| `COOKIE_DOMAIN` | ว่าง (host-only) | ตั้งเฉพาะเมื่อ frontend/API คนละ subdomain |
| `RATE_LIMIT_LOGIN_PER_MINUTE` | `5` | จำนวน login ต่อ IP ต่อนาที |
| `RATE_LIMIT_REFRESH_PER_MINUTE` | `10` | จำนวน refresh ต่อ IP ต่อนาที |
| `FRONTEND_ORIGIN` | `http://localhost:5173` | CORS |
| `MAX_UPLOAD_SIZE_MB` | `20` | ขนาดไฟล์สูงสุด |
| `MAX_PDF_PAGES` | `100` | จำนวนหน้าสูงสุด |
| `DAILY_FILE_QUOTA` | `10` | Quota ไฟล์/ผู้ใช้/วัน |
| `DAILY_PAGE_QUOTA` | `200` | Quota หน้า/ผู้ใช้/วัน |
| `GLOBAL_DAILY_FILE_QUOTA` | `100` | Quota ไฟล์ทั้งระบบ/วัน |
| `GEMINI_API_KEY` | ต้องตั้งเอง | API key สำหรับ Gemini (ว่าง/`replace_me` → งาน fail) |
| `GEMINI_MODEL` | `gemini-3.5-flash` | ชื่อโมเดล |
| `GEMINI_API_BASE` | `https://generativelanguage.googleapis.com/v1beta` | REST endpoint |
| `GEMINI_TIMEOUT_SECONDS` | `60` | Timeout ต่อครั้ง |
| `MAX_SUMMARY_CHARS` | `60000` | จำนวนตัวอักษรสูงสุดที่ส่งให้ AI |
| `MIN_TEXT_LENGTH` | `50` | ต่ำกว่านี้ถือว่าไม่มี text layer |
| `MAX_JOB_ATTEMPTS` | `3` | จำนวนครั้งสูงสุดก่อน mark `failed` |
| `PROCESSING_TIMEOUT_MINUTES` | `15` | ใช้ตรวจ stale processing |
| `QUEUE_TIMEOUT_MINUTES` | `30` | ใช้ตรวจ stale queued |

> ภายใน Docker Compose จะ override `DATABASE_URL`, `REDIS_URL` และ `S3_ENDPOINT_URL` ให้ชี้ไปที่ชื่อ service (`postgres`, `redis`, `s3mock`) โดยอัตโนมัติ

---

## API (Phase 1–5)

### Health

| Method | Endpoint | คำอธิบาย |
|---|---|---|
| GET | `/api/v1/health` | Liveness — ตอบ 200 ทันทีถ้า process ทำงาน |
| GET | `/api/v1/health/ready` | Readiness — ตรวจ PostgreSQL, Redis, S3 storage |

### Authentication

| Method | Endpoint | Success | คำอธิบาย |
|---|---|---|---|
| POST | `/api/v1/auth/register` | 201 | สมัครสมาชิก (email ไม่สนตัวพิมพ์) |
| POST | `/api/v1/auth/login` | 200 | เข้าสู่ระบบ + set refresh cookie |
| POST | `/api/v1/auth/refresh` | 200 | ออก access token ใหม่ + rotate refresh |
| POST | `/api/v1/auth/logout` | 204 | เพิกถอน refresh token + ลบ cookie |
| GET | `/api/v1/me` | 200 | ข้อมูลผู้ใช้ปัจจุบัน (ต้องใช้ Bearer token) |

- Access token อายุ 15 นาที ส่งใน `Authorization: Bearer <token>`
- Refresh token เป็น opaque token เก็บเฉพาะ SHA-256 hash ใน DB และส่งผ่าน HttpOnly cookie (`Path=/api/v1/auth`)
- Refresh token ใช้ได้ครั้งเดียว — ถ้านำตัวเก่ามาใช้ซ้ำ ระบบจะ revoke token ทั้ง family และตอบ `401 REFRESH_TOKEN_REUSED`
- Login เกิน 5 ครั้ง/นาที/IP → `429 RATE_LIMITED`; refresh เกิน 10 ครั้ง/นาที/IP → `429`

**Login response (200):**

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

**Readiness response (200):**

```json
{
  "status": "ok",
  "services": {
    "database": { "status": "ok", "latency_ms": 4 },
    "redis": { "status": "ok", "latency_ms": 2 },
    "storage": { "status": "ok", "latency_ms": 9 }
  },
  "version": "0.1.0",
  "timestamp": "2026-12-04T08:00:00Z"
}
```

ถ้ามีบริการใดไม่พร้อม จะตอบ `503` พร้อม `status: "degraded"` และ service ที่มีปัญหาเป็น `"error"`
Frontend ยังอ่าน body นี้ได้เพื่อแสดงผลรายบริการ

Error ทุกตัวใช้รูปแบบเดียวกัน:

```json
{
  "error": {
    "code": "NOT_FOUND",
    "message": "Not Found",
    "details": null
  }
}
```

### Documents

ทุก endpoint ต้องใช้ `Authorization: Bearer <access_token>` และเข้าถึงได้เฉพาะเอกสารของผู้ใช้เอง

| Method | Endpoint | Success | คำอธิบาย |
|---|---|---|---|
| GET | `/api/v1/documents` | 200 | List + `page`, `page_size`, `status` |
| POST | `/api/v1/documents` | 202 | อัปโหลด PDF (`multipart/form-data`, field `file`) |
| GET | `/api/v1/documents/{id}` | 200 | รายละเอียดเอกสาร |
| GET | `/api/v1/documents/{id}/status` | 200 | สถานะ + `error_code` + `attempt_count` |
| GET | `/api/v1/documents/{id}/file` | 200 | Stream PDF (ตรวจ ownership) |
| GET | `/api/v1/documents/{id}/summary` | 200 | Summary + key points (404 ถ้ายังไม่มี) |
| GET | `/api/v1/documents/{id}/tasks` | 200 | Task ทั้งหมดที่มาจากเอกสาร (รวม draft) |
| POST | `/api/v1/documents/{id}/reprocess` | 202 | ประมวลผลใหม่ (`completed`/`failed` เท่านั้น) |
| DELETE | `/api/v1/documents/{id}` | 204 | ลบ record + object ใน storage |

**Upload response (202):**

```json
{
  "document_id": "uuid",
  "filename": "meeting.pdf",
  "status": "queued",
  "page_count": 12
}
```

**ข้อจำกัดและ error code:**

| เงื่อนไข | HTTP | Code |
|---|---|---|
| ไม่ใช่ PDF (Content-Type หรือ magic bytes ผิด) | 415 | `INVALID_FILE_TYPE` |
| เปิด PDF ไม่ได้ / PDF มีรหัสผ่าน | 422 | `INVALID_PDF` |
| ไฟล์เกิน `MAX_UPLOAD_SIZE_MB` | 413 | `FILE_TOO_LARGE` |
| หน้าเกิน `MAX_PDF_PAGES` | 422 | `TOO_MANY_PAGES` |
| เกิน quota ไฟล์/วัน | 429 | `DAILY_FILE_QUOTA_EXCEEDED` |
| เกิน quota หน้า/วัน | 429 | `DAILY_PAGE_QUOTA_EXCEEDED` |
| เกิน quota ทั้งระบบ/วัน | 429 | `GLOBAL_QUOTA_EXCEEDED` |
| ไม่พบเอกสาร หรือไม่ใช่เจ้าของ | 404 | `DOCUMENT_NOT_FOUND` |
| ไม่พบ task หรือไม่ใช่เจ้าของ | 404 | `TASK_NOT_FOUND` |
| เปลี่ยนสถานะ task ที่ไม่ได้รับอนุญาต | 422 | `INVALID_STATUS_TRANSITION` |
| ไม่มี text layer (PDF สแกน) | 422 | `NO_TEXT_LAYER` |
| ยังไม่มี summary | 404 | `SUMMARY_NOT_FOUND` |
| เรียก reprocess ขณะ queued/processing | 409 | `DOCUMENT_BUSY` |
| AI provider ล้มเหลวถาวร/ครบ retry | 422 (*) | `AI_PROVIDER_ERROR` |
| อ่าน/เขียน object storage ไม่ได้ | 503 | `STORAGE_ERROR` |
| enqueue งานไม่สำเร็จ | — (*) | `QUEUE_TIMEOUT` |
| งานค้างนานเกินกำหนด | — (*) | `PROCESSING_TIMEOUT` |

> (*) error จาก worker จะบันทึกใน `documents.error_code` และเห็นผ่าน `GET /{id}` หรือ `GET /{id}/status`

- ตรวจ magic bytes `%PDF-` ก่อนเปิดด้วย PyMuPDF
- ชื่อไฟล์ถูก sanitize (ตัด path, control characters, จำกัด 255 ตัวอักษร)
- เก็บไฟล์ที่ key `documents/{user_id}/{document_id}.pdf`
- อัปโหลดสำเร็จจะ enqueue งาน Celery ทันที (`queued`)
- `GET /{id}/status` จะ mark เป็น `failed` อัตโนมัติเมื่อ `queued` เกิน 30 นาที หรือ `processing` เกิน 15 นาที
- Ownership ใช้ `404` แทน `403` เพื่อไม่ยืนยันการมีอยู่ของเอกสารของผู้ใช้อื่น

### PDF Processing & Summary

ขั้นตอนใน worker (`app.workers.tasks.process_document_task`):

1. **Atomic claim** — `UPDATE ... WHERE status = 'queued' RETURNING ...`; ถ้าไม่มี row แสดงว่างานซ้ำ/ถูกยกเลิก → จบแบบ no-op
2. ดาวน์โหลด PDF จาก S3
3. PyMuPDF สกัดข้อความแยกหน้า; ถ้าข้อความรวมน้อยกว่า `MIN_TEXT_LENGTH` → `NO_TEXT_LAYER` (permanent)
4. ส่งข้อความ (ตัดที่ `MAX_SUMMARY_CHARS`) ให้ Gemini ด้วย `responseSchema` (JSON structured output)
5. Validate ด้วย Pydantic (`summary`, `key_points`) แล้ว UPSERT ลง `summaries`
6. เปลี่ยนสถานะเป็น `completed` พร้อม `processed_at`

Retry policy:

| ประเภท | ตัวอย่าง | การจัดการ |
|---|---|---|
| Transient | Gemini 429/5xx, network, storage timeout | กลับเป็น `queued`, backoff 30s → 120s → 300s |
| Permanent | `NO_TEXT_LAYER`, `INVALID_PDF`, `TOO_MANY_PAGES` | `failed` ทันที ไม่ retry |
| ครบ `MAX_JOB_ATTEMPTS` | ยังล้มเหลว | `failed` + `AI_PROVIDER_ERROR` หรือ `STORAGE_ERROR` |

- `POST /{id}/reprocess` รีเซ็ต attempt/error แล้ว enqueue ใหม่; summary เดิมยังอ่านได้จนกว่าผลใหม่จะสำเร็จ
- Summary เก็บ 1 แถวต่อเอกสาร (`UNIQUE(document_id)`) และ cascade เมื่อลบเอกสาร
- หลัง summary สำเร็จ worker จะเรียก Gemini อีกครั้งเพื่อดึง Action Items แล้วบันทึกเป็น Task `draft`

### Tasks

ทุก endpoint ต้องใช้ `Authorization: Bearer <access_token>` และเข้าถึงได้เฉพาะ task ของผู้ใช้เอง

| Method | Endpoint | Success | คำอธิบาย |
|---|---|---|---|
| GET | `/api/v1/tasks` | 200 | List + `status`, `document_id`, `page`, `page_size` |
| POST | `/api/v1/tasks` | 201 | สร้างเอง (เป็น `pending` เสมอ) |
| GET | `/api/v1/tasks/{id}` | 200 | รายละเอียด task |
| POST | `/api/v1/tasks/{id}/confirm` | 200 | `draft` → `pending` + `confirmed_at` |
| POST | `/api/v1/tasks/confirm-bulk` | 200 | ยืนยันหลาย draft (`{"task_ids": [...]}`) |
| PATCH | `/api/v1/tasks/{id}` | 200 | แก้ไขบางส่วน / เปลี่ยนสถานะ |
| DELETE | `/api/v1/tasks/{id}` | 204 | ลบ task |

**Transition ที่อนุญาต**

| จาก | ไปได้ |
|---|---|
| `draft` | `pending` (confirm เท่านั้น), `cancelled` |
| `pending` | `in_progress`, `done`, `cancelled` |
| `in_progress` | `done`, `pending`, `cancelled` |
| `done` | `in_progress` (reopen) |
| `cancelled` | `pending` (reopen) |

- `POST /tasks` รับ `status` ไม่ได้ (client สร้าง `draft` เองไม่ได้ — สงวนให้ AI)
- `done` ตั้ง `completed_at`; reopen ล้าง `completed_at`
- วันที่เดี่ยว (ไม่มีเวลา) ตีความเป็น 23:59:59 Asia/Bangkok แล้วเก็บเป็น UTC
- รองรับปี พ.ศ. (2569 → 2026) และปฏิเสธปีนอกช่วง 2000–2100
- วันที่สัมพัทธ์ เช่น "สัปดาห์หน้า" → `due_date = null` และต่อท้าย description ด้วย `(ระบุในเอกสาร: "...")`
- Reprocess ลบเฉพาะ draft เดิมของเอกสารนั้น; task ที่ยืนยันแล้ว (`pending` ขึ้นไป) ยังอยู่โดย `document_id` กลายเป็น `NULL` เมื่อลบเอกสาร

**Bulk confirm response (200):**

```json
{ "confirmed": 3, "skipped": 1 }
```

---

## Project Structure

```text
Project1/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # health, auth, users, documents, tasks routers
│   │   ├── core/            # config, logging, errors, security
│   │   ├── models/          # users, refresh_tokens, documents, summaries, tasks
│   │   ├── schemas/         # Pydantic request/response models
│   │   ├── services/        # health, storage, auth, documents, pdf, gemini, task_extraction, task_service
│   │   ├── workers/         # Celery app + process_document_task
│   │   ├── database.py      # SQLAlchemy engine/session
│   │   └── main.py
│   ├── alembic/             # migrations (0001_auth … 0004_tasks)
│   ├── scripts/             # generate_eval_fixtures.py, eval_ai.py
│   ├── tests/               # health + auth + documents + processing + tasks integration tests
│   │   └── fixtures/        # 10 synthetic PDFs + ai_eval.json
│   ├── Dockerfile
│   ├── requirements.txt
│   └── pyproject.toml
├── frontend/
│   └── src/
│       ├── components/      # AppShell, PdfViewer, TaskCard, dialogs, guards, badges
│       ├── context/         # AuthContext (access token in memory)
│       ├── hooks/           # useHealth
│       ├── lib/             # error code → ข้อความไทย, วันที่/ตัวเลข format
│       ├── pages/           # Auth, Dashboard, Documents, DocumentDetail, Tasks, SystemHealth, NotFound
│       ├── services/        # api client (refresh single-flight), auth, documents, tasks
│       └── types/           # auth / documents / tasks
├── docs/
│   ├── architecture.md      # Mermaid: system, sequence, ER, lifecycle
│   ├── ai-eval.md           # AI quality metrics + per-fixture results
│   └── deployment.md        # production checklist + deploy steps
├── .github/workflows/
│   └── ci.yml               # backend lint/test/coverage + frontend lint/build
├── docker-compose.yml
├── .env.example
├── .gitignore
├── HANDOFF.md
└── README.md
```

---

## Tests & Quality

```powershell
# integration tests ต้องมี PostgreSQL + Redis + S3Mock จาก Docker
docker compose up -d postgres redis s3mock

cd backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .

cd ..\frontend
npm.cmd run lint
npm.cmd run build
```

Phase 1–6 มี **53 tests** ครอบคลุม liveness/readiness, error envelope, auth ทั้งหมด
(register, login, cookie, refresh rotation, reuse detection, logout, rate limit),
การจัดการเอกสาร (upload, magic bytes, ขนาด, จำนวนหน้า, quota 3 ระดับ,
list/detail/status/file/delete, ownership isolation, ชื่อไฟล์, stale timeout),
การประมวลผล PDF (text extraction, text layer ว่าง, Gemini parser, retry,
atomic claim, duplicate delivery, reprocess, summary isolation, enqueue failure)
และ task management (date normalization พ.ศ./timezone, structured output validation,
draft creation, confirm/bulk confirm, transition rules, ownership isolation,
reprocess draft cleanup, การลบเอกสารโดยคง task ที่ยืนยันแล้ว)
โดยใช้ฐานข้อมูลแยก `documind_test`, Redis DB 15 และ bucket แยก `documind-test-files`
Coverage ปัจจุบัน **92.8%** และ CI บังคับขั้นต่ำ **70%** ผ่าน `--cov-fail-under=70`

**CI (GitHub Actions)** รันอัตโนมัติเมื่อ push/PR ไป `main`:
backend (ruff + alembic + pytest + coverage) และ frontend (oxlint + tsc + vite build)
โดยใช้ service containers: `postgres:16`, `redis:7`, `adobe/s3mock`

### AI Evaluation

```powershell
cd backend
.\.venv\Scripts\python.exe scripts\eval_ai.py --write-doc
```

สคริปต์นี้เรียก Gemini จริงกับ fixtures 10 ไฟล์ (ไม่รันใน CI) และเขียนผลลง
`tmp/ai_eval_result.json` กับ `docs/ai-eval.md`

---

## Roadmap

| Phase | ขอบเขต | สถานะ |
|---|---|---|
| 1 | Project setup, health checks, Docker, frontend shell | ✅ |
| 2 | Database models + Authentication (JWT rotation) | ✅ |
| 3 | Document upload + storage + ownership | ✅ |
| 4 | PDF processing + AI summary | ✅ |
| 5 | Action item extraction + Task management | ✅ |
| 6 | Testing, CI/CD, deployment, portfolio docs | กำลังทำ (CI + docs + eval harness + Frontend UI v1.0 เสร็จ; รอ AI quota และ production deploy) |
| 7 | v1.1 RAG Chat with PDF (pgvector) | ยังไม่เริ่ม |
| 8 | v1.2 Automation Notifications (Celery Beat) | ยังไม่เริ่ม |

---

## Known Limitations (v1.0)

- ไม่รองรับ PDF สแกน / ไม่มี OCR
- ไม่มี email verification
- Summary ไม่เก็บเวอร์ชันเก่า (reprocess = overwrite)
- อัปเดตสถานะด้วย polling ไม่ใช่ real-time
- คุณภาพ AI ขึ้นกับ text layer และภาษาของเอกสาร
- วันที่สัมพัทธ์ไม่ถูก resolve (ยึดหลัก "ห้ามเดา")
- Demo สาธารณะมี quota จำกัดเพื่อคุมค่าใช้จ่าย

---

## Security Notes

- `.env` ถูก ignore และต้องไม่ commit
- Access token เก็บใน memory ฝั่ง Frontend (ห้าม localStorage)
- Refresh token เก็บเป็น httpOnly cookie + hash ใน DB
- ไฟล์ PDF เก็บใน private bucket และเข้าถึงผ่าน endpoint ที่ตรวจสิทธิ์
- ห้าม log เนื้อหาเอกสาร, password, token หรือ API key
