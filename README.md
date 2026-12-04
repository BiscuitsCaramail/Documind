# DocuMind AI

**Intelligent Document & Task Automation Platform** — อ่าน สรุป และเปลี่ยนเอกสาร PDF ให้เป็นงานที่ต้องทำ

> สถานะปัจจุบัน: **Phase 1 — Project Setup เสร็จสมบูรณ์**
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

## Current Status — Phase 1

| รายการ | สถานะ |
|---|---|
| Git repository + โครงสร้างโปรเจกต์ | ✅ |
| FastAPI + `/api/v1/health` + `/api/v1/health/ready` | ✅ |
| PostgreSQL 16, Redis 7, S3-compatible storage ผ่าน Docker Compose | ✅ |
| Dockerfile เดียวใช้ทั้ง API และ Worker | ✅ |
| React + TypeScript + Tailwind CSS + Router + TanStack Query | ✅ |
| หน้า Overview แสดงสถานะ services แบบ real-time (poll 15s) | ✅ |
| `.env.example`, `.gitignore`, `.dockerignore`, README | ✅ |
| Automated tests สำหรับ health endpoints | ✅ |

**เกณฑ์ผ่าน Phase 1:** `docker compose up` แล้ว `/api/v1/health/ready` ตอบ `200` และ Frontend แสดงสถานะ connected

Phase ถัดไป: **Phase 2 — Database & Authentication** (ยังไม่เริ่ม)

---

## Tech Stack

| ส่วน | เทคโนโลยี |
|---|---|
| Frontend | React 19 + TypeScript + Vite |
| Styling | Tailwind CSS v4 |
| Routing / Server state | React Router + TanStack Query |
| Backend | Python 3.12 + FastAPI |
| Validation | Pydantic v2 / pydantic-settings |
| ORM / Migration | SQLAlchemy 2.0 (sync) + Alembic (Phase 2) |
| Database | PostgreSQL 16 |
| AI | Google Gemini API (Phase 4) |
| PDF | PyMuPDF (Phase 3) |
| Background jobs | Celery + Redis |
| Object storage | S3Mock (dev) / Cloudflare R2 หรือ S3 (prod) |
| Containers | Docker Compose |
| Testing | Pytest + httpx |

---

## Architecture (Phase 1)

```text
┌─────────────────────────────┐
│  React + TypeScript (Vite)  │
│  TanStack Query + Router    │
└──────────────┬──────────────┘
               │ HTTP REST (JSON)
               ▼
┌─────────────────────────────┐
│      FastAPI (Backend)      │
│  /health · /health/ready    │
└───┬───────────┬─────────────┘
    │           │
    │           ├──────────────► PostgreSQL 16
    │           │
    │           ├──────────────► Redis 7 ◄──── Celery Worker
    │           │
    │           └──────────────► S3Mock / R2 (bucket: documind-files)
    │
    └── readiness checks ยิงจริงทั้ง 3 บริการ
```

ไฟล์ PDF จะถูกเก็บนอก webroot และเข้าถึงผ่าน endpoint ที่ตรวจ ownership เท่านั้น (Phase 3)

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

เปิด http://localhost:5173 — หน้า Overview จะแสดงสถานะ FastAPI, PostgreSQL, Redis และ S3 storage
ถ้า API ยังไม่พร้อม จะมีคำแนะนำให้รัน `docker compose up -d`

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
| `FRONTEND_ORIGIN` | `http://localhost:5173` | CORS |
| `MAX_UPLOAD_SIZE_MB` | `20` | ขนาดไฟล์สูงสุด |
| `MAX_PDF_PAGES` | `100` | จำนวนหน้าสูงสุด |
| `DAILY_FILE_QUOTA` | `10` | Quota ไฟล์/ผู้ใช้/วัน |

> ภายใน Docker Compose จะ override `DATABASE_URL`, `REDIS_URL` และ `S3_ENDPOINT_URL` ให้ชี้ไปที่ชื่อ service (`postgres`, `redis`, `s3mock`) โดยอัตโนมัติ

---

## API (ที่มีใน Phase 1)

| Method | Endpoint | คำอธิบาย |
|---|---|---|
| GET | `/api/v1/health` | Liveness — ตอบ 200 ทันทีถ้า process ทำงาน |
| GET | `/api/v1/health/ready` | Readiness — ตรวจ PostgreSQL, Redis, S3 storage |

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

---

## Project Structure

```text
DocuMind-AI/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # health router (auth/documents/tasks ใน Phase ถัดไป)
│   │   ├── core/            # config, logging, error handlers
│   │   ├── schemas/         # Pydantic response models
│   │   ├── services/        # health checks, S3 client
│   │   ├── workers/         # Celery app (tasks จะเพิ่มใน Phase 4)
│   │   ├── database.py      # SQLAlchemy engine/session (รอ models ใน Phase 2)
│   │   └── main.py
│   ├── tests/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── pyproject.toml
├── frontend/
│   └── src/
│       ├── components/      # AppShell, ServiceCard, StatusPill, Brand
│       ├── hooks/           # useHealth
│       ├── pages/           # Overview, NotFound
│       ├── services/        # fetch wrapper
│       └── types/
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

---

## Tests & Quality

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .

cd ..\frontend
npm run build
```

Phase 1 มี test สำหรับ liveness, readiness (ok/degraded) และ error envelope
เป้าหมาย coverage ≥ 70% จะเริ่มบังคับใน CI ที่ Phase 6

---

## Roadmap

| Phase | ขอบเขต | สถานะ |
|---|---|---|
| 1 | Project setup, health checks, Docker, frontend shell | ✅ |
| 2 | Database models + Authentication (JWT rotation) | ถัดไป |
| 3 | Document upload + storage + ownership | ยังไม่เริ่ม |
| 4 | PDF processing + AI summary | ยังไม่เริ่ม |
| 5 | Action item extraction + Task management | ยังไม่เริ่ม |
| 6 | Testing, CI/CD, deployment, portfolio docs | ยังไม่เริ่ม |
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
- Access token จะเก็บใน memory ฝั่ง Frontend (Phase 2)
- Refresh token จะเก็บเป็น httpOnly cookie + hash ใน DB (Phase 2)
- ไฟล์ PDF เก็บใน private bucket และเข้าถึงผ่าน endpoint ที่ตรวจสิทธิ์ (Phase 3)
- ห้าม log เนื้อหาเอกสาร, password, token หรือ API key
