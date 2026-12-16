# DocuMind AI

[![CI](https://github.com/BiscuitsCaramail/Documind/actions/workflows/ci.yml/badge.svg)](https://github.com/BiscuitsCaramail/Documind/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-blue)
![React](https://img.shields.io/badge/React-19-61dafb)
![FastAPI](https://img.shields.io/badge/FastAPI-0.165-009688)

**Intelligent Document & Task Automation Platform** — อ่าน สรุป และเปลี่ยนเอกสาร PDF ให้เป็นงานที่ต้องทำ

> สถานะ: **Phase 1–9 เสร็จครบ (v1.2)** — เหลือ production deploy + Demo URL (รอ credentials) และ Demo Video
> Stack หลัก: React + TypeScript · FastAPI · PostgreSQL + pgvector · Redis + Celery · Gemini

**ทำอะไรได้บ้าง**

- สรุปเอกสารและดึงประเด็นสำคัญ พร้อมอ้างอิงเลขหน้า
- เปลี่ยน Action Items ในเอกสารเป็น Task Draft ให้ตรวจก่อนยืนยัน
- ถาม-ตอบกับเอกสาร (RAG) พร้อม citation ที่กระโดดไปหน้า PDF ได้
- จัดการงานและแจ้งเตือนกำหนดส่ง (3 วัน / 1 วัน / วันครบกำหนด)
- คุมโควตา AI รายวันไม่ให้ใช้เกิน พร้อมหยุดและกลับมาทำงานเองวันถัดไป

**สารบัญ:** [เริ่มใช้งานเร็ว](#เริ่มใช้งานเร็ว) · [ใช้ประจำวัน](#ใช้ประจำวัน) · [โควตา AI](#โควตา-ai-กันใช้เกินโควตา) · [Screenshots](#screenshots) · [ภาพรวม](#overview) · [สถานะการพัฒนา](#สถานะการพัฒนา) · [Tech Stack](#tech-stack) · [API](#api-phase-1-8) · [Environment Variables](#environment-variables)

---

## Screenshots

ภาพหน้าจอจากแอปจริง (UI v1.2) — เก็บไฟล์ไว้ที่ [`docs/screenshots/`](docs/screenshots)

| หน้า | ภาพ |
|---|---|
| Dashboard | ![Dashboard](docs/screenshots/01-dashboard.png) |
| เอกสารของฉัน | ![Documents](docs/screenshots/02-documents.png) |
| รายละเอียดเอกสาร + PDF preview | ![Document preview](docs/screenshots/03-document-preview.png) |
| สรุป + ประเด็นสำคัญจาก AI | ![AI summary](docs/screenshots/04-ai-summary.png) |
| ถาม-ตอบกับเอกสารพร้อม citation | ![RAG chat](docs/screenshots/05-rag-chat-citations.png) |
| งานของฉัน (Tasks) | ![Tasks](docs/screenshots/06-tasks.png) |
| การแจ้งเตือน | ![Notifications](docs/screenshots/07-notifications.png) |
| System health | ![System health](docs/screenshots/08-system-health.png) |
| โควตา AI รายวัน | ![AI quota](docs/screenshots/09-ai-quota.png) |

---

## เริ่มใช้งานเร็ว

### สิ่งที่ต้องมี

| เครื่องมือ | เวอร์ชันที่ทดสอบ |
|---|---|
| Windows 10/11 + PowerShell 5.1 | — |
| Docker Desktop (เปิดอยู่) | — |
| Python | 3.12 |
| Node.js | 20+ (ทดสอบด้วย 24) |
| Git | — |

### ครั้งแรก (ติดตั้งครั้งเดียว)

```powershell
# 1) คัดลอกค่าตั้งต้น แล้วใส่ GEMINI_API_KEY ใน .env
Copy-Item .env.example .env
notepad .env

# 2) dependencies ของ backend
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cd ..

# 3) dependencies ของ frontend
cd frontend
npm install
cd ..
```

### เปิดใช้งาน

```powershell
powershell -ExecutionPolicy Bypass -File scripts\dev.ps1 start
```

คำสั่งเดียวนี้จัดการให้ทั้งหมด: เปิด Docker Desktop ถ้ายังไม่ขึ้น → เปิด PostgreSQL / Redis / S3Mock →
อัปเดต migration → เปิด API (8000) หน้าเว็บ (5173) และ worker/beat ให้เบื้องหลัง

จากนั้นเปิด **http://localhost:5173**
บัญชี demo: `demo@documind.dev` / `DemoPass123!`

> ครั้งแรกอาจใช้เวลา 2–3 นาที (build/tิดตั้ง dependency) ครั้งถัดไปประมาณ 1 นาที

---

## ใช้ประจำวัน

| ต้องการ | คำสั่ง |
|---|---|
| เปิดทุกอย่าง | `powershell -ExecutionPolicy Bypass -File scripts\dev.ps1 start` |
| ปิดแค่หน้าเว็บ (worker ประมวลผลต่อ) | `powershell -ExecutionPolicy Bypass -File scripts\dev.ps1 stop` |
| ปิดทุกอย่างให้เครื่องว่าง | `powershell -ExecutionPolicy Bypass -File scripts\dev.ps1 stop-all` |
| ดูสถานะ + โควตา AI | `powershell -ExecutionPolicy Bypass -File scripts\dev.ps1 status` |

**ตัวช่วยคลิกเดียว (ไม่ได้เก็บใน git)**

ถ้าชอบดับเบิลคลิก ให้สร้างไฟล์ 2 ไฟล์นี้ไว้ที่ root ของโปรเจกต์:

`start_documind.cmd`

```bat
@echo off
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\dev.ps1" start
echo.
pause
```

`stop_documind.cmd`

```bat
@echo off
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\dev.ps1" stop-all
echo.
pause
```

**ไม่มีอะไรเปิดเองตอนล็อกอิน Windows** (ค่าเริ่มต้น ตั้งใจให้เครื่องเบา)
ถ้าอยากให้ worker/beat เปิดเองทุกครั้งที่ล็อกอิน:

```powershell
powershell -ExecutionPolicy Bypass -File backend\scripts\install_autostart.ps1          # เปิด
powershell -ExecutionPolicy Bypass -File backend\scripts\install_autostart.ps1 -Remove  # ปิด
```

Log ทั้งหมดอยู่ที่ `backend\logs\` (`api.log`, `frontend.log`, `supervisor.log`, `worker.log`)

---

## โควตา AI (กันใช้เกินโควตา)

| ตัวแปร | ค่าเริ่มต้น | ความหมาย |
|---|---|---|
| `AI_DAILY_GENERATION_LIMIT` | `15` | จำนวนครั้งที่เรียก Gemini เพื่อสรุป/ดึงงาน/แชท ต่อวัน (ทั้งระบบ) |
| `AI_DAILY_EMBEDDING_LIMIT` | `200` | จำนวนข้อความที่ฝังเวกเตอร์ต่อวัน (chunk + คำถาม) |

- รีเซ็ตเที่ยงคืนเวลาไทย
- ใช้ครบแล้ว worker หยุดเอง เอกสารที่ค้างถูกคืนเป็น `queued` และเริ่มใหม่ให้เองในวันถัดไป
- ระหว่างหยุด: อัปโหลด / แชท / reprocess จะได้ `503 AI_QUOTA_EXHAUSTED` (หน้าเว็บขึ้นข้อความภาษาไทย)
- ดูได้ที่หน้า **System health** หรือ `GET /api/v1/health/ai-quota`
- ถ้า Gemini ตอบ `429` จริง ระบบหยุดให้ทันทีเช่นกัน

---

## Overview

DocuMind AI ช่วยผู้ใช้จัดการเอกสาร PDF ที่มีข้อความจำนวนมาก โดยใช้ AI อ่านและสรุปเนื้อหา ดึง Action Items และเสนอเป็น Task Draft ให้ผู้ใช้ตรวจสอบก่อนยืนยัน

**ปัญหาที่แก้:** ผู้ใช้เสียเวลาอ่านรายงานประชุม เอกสารงาน และเอกสารการเรียนเพื่อค้นหาสิ่งที่ต้องทำ ระบบจึงสรุปประเด็นสำคัญและแปลงสิ่งที่ต้องดำเนินการเป็น Task ที่จัดการต่อได้

### ขอบเขต v1.2

- PDF ที่มี Text Layer เท่านั้น (ไม่ทำ OCR)
- ไฟล์ไม่เกิน 20 MB และไม่เกิน 100 หน้า (ปรับได้ผ่าน env)
- ภาษาไทยและอังกฤษ
- Summary + Key Points, Action Items, Task Draft review, Task management
- **ถาม-ตอบกับเอกสาร (RAG) พร้อม citation เลขหน้า แยก session ต่อเอกสาร**
- **In-app Notification: เตือนงานก่อนครบกำหนด 3 วัน / 1 วัน / วันครบกำหนด (Celery Beat)**
- ประมวลผลเบื้องหลังด้วย Celery + Redis; embedding เก็บใน PostgreSQL + pgvector

---

## สถานะการพัฒนา

ทุก Phase (1–9) ผ่านเกณฑ์แล้ว — ตารางนี้ใช้เป็นหลักฐานย้อนหลังว่าแต่ละส่วนทำอะไร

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
| Coverage report + gate ≥ 70% (`pytest-cov`, 93.1%) | ✅ |
| GitHub Actions CI: backend lint/tests/coverage + frontend lint/build | ✅ |
| AI evaluation fixtures 10 ไฟล์ + `scripts/eval_ai.py` | ✅ (ผ่านเกณฑ์ทุกตัว 2026-12-10) |
| Architecture + ER diagram (`docs/architecture.md`) | ✅ |
| Deployment guide + production checklist (`docs/deployment.md`) | ✅ |
| Frontend UI v1.0: Login/Register, Dashboard, Documents, Detail, Tasks, System health | ✅ |
| PDF viewer ด้วย `pdfjs-dist` (page nav + zoom + fit width) | ✅ |
| Protected routes + refresh single-flight + access token ใน memory | ✅ |
| pgvector + migration `0005_rag` (`document_chunks`, `chat_sessions`, `chat_messages`) | ✅ |
| Embedding `gemini-embedding-001` (1536 มิติ) + chunk 1,000/150 แยกตามหน้า | ✅ |
| Retrieval top-k 6 + similarity threshold 0.60 + guard เมื่อ context ไม่พอ | ✅ |
| Chat API พร้อม citation จาก chunk จริง + backfill script (`scripts/reindex_documents.py`) | ✅ |
| Chat UI ในหน้า Document Detail (session list, composer, citation jump ไปหน้า PDF) | ✅ |
| Automated tests: RAG chunking/retrieval/chat/ownership (13 tests) | ✅ |
| ตาราง `notifications` + unique `(task_id, type, notify_date)` | ✅ |
| Celery Beat รันงานเตือนรายวัน 08:00 Asia/Bangkok | ✅ |
| Notification list / unread count / mark read / mark all read | ✅ |
| หน้า `/notifications` + badge บนเมนู + ทดสอบ job ซ้ำแบบ idempotent | ✅ |
| Automated tests: notifications (9 tests) | ✅ |
| Worker + Beat เปิดเองเมื่อ logon (ทางเลือก, ปัจจุบันปิดอยู่ — `dev.ps1 start` เปิดให้แทน) | ✅ |
| เพดานโควตา AI รายวัน + หยุด worker อัตโนมัติเมื่อโควตาใกล้หมด | ✅ |
| หน้า System health แสดงโควตา AI และเวลากลับมาทำงาน | ✅ |
| Production deploy + Demo URL | ⏳ รอ credentials/บัญชี platform |

**เกณฑ์ผ่าน Phase 1:** `docker compose up` แล้ว `/api/v1/health/ready` ตอบ `200` และ Frontend แสดงสถานะ connected — **ผ่านแล้ว**

**เกณฑ์ผ่าน Phase 2:** auth tests ผ่านทั้งหมด, login ผิด 6 ครั้งได้ `429`, refresh ใช้ซ้ำไม่ได้ — **ผ่านแล้ว**

**เกณฑ์ผ่าน Phase 3:** อัปโหลด/ดู/ลบได้, object หายจริงหลังลบ, ownership แยกผู้ใช้ชัดเจน — **ผ่านแล้ว**

**เกณฑ์ผ่าน Phase 4:** PDF ปกติ → `completed` + summary, PDF สแกน → `failed` + `NO_TEXT_LAYER`, worker timeout → สถานะไม่ค้าง — **ผ่านแล้ว** (live test ด้วย `gemini-3.5-flash`: PDF 3 หน้า → `completed` + summary ภาษาไทย, PDF สแกน → `NO_TEXT_LAYER`)

**เกณฑ์ผ่าน Phase 5:** extraction ผ่านเกณฑ์ข้อ 11.2, draft ไม่ซ้ำหลัง reprocess, transition ที่ผิดถูก reject — **ผ่านแล้ว** (live test: PDF 2 หน้า → `completed`, ได้ 4 task drafts, due date 2027-03-15 → `16:59:59Z`, `draft → done` = `422 INVALID_STATUS_TRANSITION`, reprocess ได้ draft ชุดใหม่ 4 รายการโดยไม่ทวีคูณ และ task ที่ยืนยันแล้วยังอยู่)

**เกณฑ์ผ่าน Phase 6:** tests ครบ + coverage ≥ 70%, CI เขียว, AI eval ผ่านเกณฑ์, เอกสาร architecture/ER/deployment ครบ — **ผ่านแล้ว** (tests 53 passed / coverage 92.8%, CI เขียว, AI eval รันเต็มรอบ 2026-12-10 ผ่านทุกเกณฑ์: recall 100%, false positive 0%, deadline hallucination 0, JSON valid 100% — ดู [docs/ai-eval.md](docs/ai-eval.md))
**เกณฑ์ผ่าน Phase 7 (v1.1 RAG Chat):** `document_chunks` + pgvector, ล็อก embedding model/dimension, chunk size/overlap/top-k/threshold, `chat_sessions` + `chat_messages`, citation จาก chunk จริง, แยก session ได้, context ไม่พอ → ตอบว่าไม่พบโดยไม่เรียก Gemini — **ผ่านแล้ว** (tests 66 passed / coverage 92.6%, live test: ถามเรื่อง deadline → ตอบพร้อม `[1]` + citation หน้า 1 similarity 0.65–0.73, ถามราคาทอง → `ไม่พบข้อมูลนี้ในเอกสาร` โดยไม่เรียก generation, คลิก citation → PDF กระโดดไปหน้าที่ถูกต้อง)
**เกณฑ์ผ่าน Phase 8 (v1.2 Notifications):** ตาราง `notifications` + unique constraint, scheduled job ด้วย Celery Beat, notification list / mark read / unread count, ทดสอบ job ซ้ำ — **ผ่านแล้ว** (tests 75 passed / coverage 93.1%, live: รัน job สองครั้งได้ `created=2` แล้ว `created=0 skipped=2`, UI แสดง badge, mark read และ mark all read ทำงาน)
**เกณฑ์ผ่าน Phase 9 (Worker automation + AI quota guard):** supervisor เปิด worker/beat ให้เอง (ตอน `start` หรือตอน logon ถ้าติดตั้ง autostart), เพดาน AI รายวันนับรวมทุก generation/embedding, ชนเพดานแล้ว worker หยุดเอง + เอกสารกลับไป `queued`, เอกสารถูกส่งเข้าคิวใหม่ให้เองวันถัดไป — **ผ่านแล้ว** (tests 84 passed / coverage 92.5%; live: trip quota แล้ว supervisor สั่งหยุด worker ภายใน 20 วิ, `clear_pause` แล้ว worker กลับมา `ready` เอง; หน่วง Docker ตอนบูตด้วย)

ส่วน Frontend UI v1.2 และ Screenshots: เสร็จแล้ว (2026-12-16); production deploy + Demo URL **รอเลือก platform และ credentials** (ดู [docs/deployment.md](docs/deployment.md)) — เหลือ Demo Video

---

## Documentation

| เอกสาร | เนื้อหา |
|---|---|
| [docs/architecture.md](docs/architecture.md) | System architecture, sequence diagram, ER diagram, task lifecycle |
| [docs/ai-eval.md](docs/ai-eval.md) | ผลประเมินคุณภาพ AI จาก fixtures 10 ไฟล์ |
| [docs/deployment.md](docs/deployment.md) | Production checklist และขั้นตอน deploy |
| [docs/screenshots/](docs/screenshots/) | ภาพหน้าจอ UI v1.2 (9 ภาพ) |
| [HANDOFF.md](HANDOFF.md) | บันทึกการทำงานและเกณฑ์ผ่านแต่ละ Phase |

---

## Frontend UI v1.2

| Route | หน้า | ความสามารถ |
|---|---|---|
| `/login`, `/register` | Auth | validation, แสดง error จาก `error.code` เป็นภาษาไทย |
| `/` | Dashboard | นับเอกสาร/งาน, กำหนดส่งถัดไป, เอกสารล่าสุด |
| `/documents` | My Documents | อัปโหลด PDF (drag & drop + progress), กรองสถานะ, แบ่งหน้า, ลบ |
| `/documents/:id` | Document Detail | PDF viewer, summary + key points, task drafts (confirm/bulk), confirmed tasks, reprocess/delete, **RAG chat** (session list, citation chip → กระโดดหน้า PDF) |
| `/tasks` | My Tasks | กรองตามสถานะ, สร้าง/แก้ไข/ลบ, เปลี่ยนสถานะ, confirm draft |
| `/notifications` | Notifications | รายการแจ้งเตือน, กรองยังไม่อ่าน, mark read / mark all read, badge บนเมนู, ลิงก์ไปงาน |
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
| Database | PostgreSQL 16 + pgvector (HNSW, cosine) |
| Auth | Argon2 (pwdlib) + JWT (PyJWT) + HttpOnly refresh cookie |
| AI | Google Gemini API — `gemini-3.8-flash` (summary/tasks/chat) + `gemini-embedding-001` (1536 มิติ) |
| PDF | PyMuPDF |
| Background jobs | Celery + Redis (worker + Celery Beat) |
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

## ทางเลือก: รันทั้งชุดด้วย Docker Compose

ถ้าไม่อยากใช้ `scripts\dev.ps1` (เช่น ต้องการรัน API ใน container):

```powershell
# 1) ค่าตั้งต้น (ครั้งแรกครั้งเดียว)
Copy-Item .env.example .env

# 2) เปิด infrastructure + API + worker + beat + migration
docker compose up -d --build
docker compose exec api alembic upgrade head

# 3) หน้าเว็บยังรันบนเครื่อง
cd frontend
npm install
npm run dev
```

| Service | URL / Port |
|---|---|
| API | http://localhost:8000 |
| Swagger UI | http://localhost:8000/docs |
| Liveness | http://localhost:8000/api/v1/health |
| Readiness | http://localhost:8000/api/v1/health/ready |
| PostgreSQL | localhost:5432 |
| Redis | localhost:6379 |
| S3Mock (S3 API) | http://localhost:9090 |

**หยุดระบบ**

```powershell
docker compose down      # หยุด containers, ข้อมูลยังอยู่
docker compose down -v   # หยุดและลบ volumes ทั้งหมด (ข้อมูลหาย)
```

> `.env` อยู่ที่ root และถูกใช้ทั้งโดย Docker Compose และ backend ที่รันบนเครื่อง
> ค่าเริ่มต้นใช้สำหรับ development เท่านั้น — ก่อน deploy ต้องเปลี่ยน `JWT_SECRET`, `APP_SECRET_KEY`, database password และ S3 credentials
>
> **หมายเหตุ S3Mock แทน MinIO:** MinIO ลบ public images (`minio/minio`, `minio/mc`) ออกในปี 2026 จึงเปลี่ยน development storage เป็น **Adobe S3Mock** ซึ่งใช้ S3 API เดียวกัน โค้ด backend ไม่ผูกกับผู้ให้บริการ และ production ยังใช้ Cloudflare R2/S3 ตามแผน
>
> ถ้ารัน worker ใน Docker ไม่ต้องเปิด supervisor บนเครื่องซ้ำ (ถ้าเปิดทั้งคู่ งานจะไม่ถูกประมวลผลซ้ำ เพราะ `claim_document` เป็น atomic)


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

### Worker + Beat (พร้อมเพดานโควตา AI)

ปกติต้องเปิด Celery worker เองทุกครั้ง — โปรเจกต์นี้แก้ด้วย supervisor ตัวเล็ก ๆ ที่:

1. เปิด `celery worker` + `celery beat` ให้ (สั่งผ่าน `scripts\dev.ps1 start` หรือ `start_documind.cmd`)
2. นับจำนวนคำขอ AI ที่ใช้ไปในแต่ละวัน (รีเซ็ตเที่ยงคืนเวลาไทย)
3. เมื่อใช้ถึงเพดานที่ตั้งไว้ → **หยุด worker ทันที** ไม่ให้กินโควตาจริงของ Gemini จนหมด
4. เอกสารที่ค้างอยู่จะถูกตั้งกลับเป็น `queued` และ **ส่งเข้าคิวใหม่เองในวันถัดไป**
5. ถ้า Docker Desktop ยังไม่ขึ้น จะรอ PostgreSQL/Redis ให้พร้อมก่อน (และลองเปิด Docker Desktop ให้)

```powershell
# ไม่ต้องทำอะไรเพิ่ม: start_documind.cmd / scripts\dev.ps1 start เปิด supervisor ให้อยู่แล้ว

# ทางเลือก (สำหรับคนที่อยากให้เปิดเองตอนล็อกอิน Windows ด้วย)
powershell -ExecutionPolicy Bypass -File backend\scripts\install_autostart.ps1
powershell -ExecutionPolicy Bypass -File backend\scripts\install_autostart.ps1 -Remove

# ดูว่า supervisor/worker ทำงานอยู่ไหม + ดูโควตา
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match "worker_supervisor|celery" }
Invoke-RestMethod http://localhost:8000/api/v1/health/ai-quota
```

Log อยู่ที่ `backend/logs/supervisor.log`, `worker.log`, `beat.log`

> รายละเอียดเพดานโควตาและพฤติกรรมตอนหยุด ดูหัวข้อ [โควตา AI](#โควตา-ai-กันใช้เกินโควตา)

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
| `GEMINI_MODEL` | `gemini-3.8-flash` | ชื่อโมเดล (ต้องรองรับ `responseSchema`) |
| `GEMINI_API_BASE` | `https://generativelanguage.googleapis.com/v1beta` | REST endpoint |
| `GEMINI_TIMEOUT_SECONDS` | `120` | Timeout ต่อครั้ง |
| `MAX_SUMMARY_CHARS` | `60000` | จำนวนตัวอักษรสูงสุดที่ส่งให้ AI |
| `MIN_TEXT_LENGTH` | `50` | ต่ำกว่านี้ถือว่าไม่มี text layer |
| `EMBEDDING_MODEL` | `gemini-embedding-001` | โมเดล embedding (ล็อกใน migration 1536 มิติ) |
| `EMBEDDING_DIMENSION` | `1536` | ขนาดเวกเตอร์ ต้องตรงกับ `document_chunks.embedding` |
| `RAG_CHUNK_SIZE` | `1000` | ตัวอักษรต่อ chunk |
| `RAG_CHUNK_OVERLAP` | `150` | overlap ระหว่าง chunk |
| `RAG_TOP_K` | `6` | จำนวน chunk ที่ดึงมาเป็น context |
| `RAG_SIMILARITY_THRESHOLD` | `0.60` | cosine similarity ขั้นต่ำก่อนส่งให้ AI |
| `RAG_MAX_CONTEXT_CHARS` | `12000` | งบตัวอักษรของ context |
| `RAG_HISTORY_MESSAGES` | `6` | จำนวนข้อความล่าสุดที่ใช้ทั้ง retrieval และ prompt |
| `CHAT_MAX_MESSAGE_CHARS` | `2000` | ความยาวคำถามสูงสุด |
| `NOTIFICATION_DAILY_HOUR_BANGKOK` | `8` | เวลารัน Celery Beat (ชั่วโมงไทย) |
| `AI_DAILY_GENERATION_LIMIT` | `15` | เพดานคำขอ generation ต่อวัน (ทั้งระบบ) |
| `AI_DAILY_EMBEDDING_LIMIT` | `200` | เพดานข้อความ embedding ต่อวัน (ทั้งระบบ) |
| `MAX_JOB_ATTEMPTS` | `3` | จำนวนครั้งสูงสุดก่อน mark `failed` |
| `PROCESSING_TIMEOUT_MINUTES` | `15` | ใช้ตรวจ stale processing |
| `QUEUE_TIMEOUT_MINUTES` | `30` | ใช้ตรวจ stale queued |

> ภายใน Docker Compose จะ override `DATABASE_URL`, `REDIS_URL` และ `S3_ENDPOINT_URL` ให้ชี้ไปที่ชื่อ service (`postgres`, `redis`, `s3mock`) โดยอัตโนมัติ

---

## API (Phase 1–8)

### Health

| Method | Endpoint | คำอธิบาย |
|---|---|---|
| GET | `/api/v1/health` | Liveness — ตอบ 200 ทันทีถ้า process ทำงาน |
| GET | `/api/v1/health/ready` | Readiness — ตรวจ PostgreSQL, Redis, S3 storage |
| GET | `/api/v1/health/ai-quota` | โควตา AI วันนี้ (used/limit/remaining) + สถานะหยุด + เวลากลับมาทำงาน |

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

### Chat — RAG (v1.1)

ทุก endpoint ต้องใช้ Bearer token และเข้าถึงได้เฉพาะเอกสาร/แชทของผู้ใช้เอง
ใช้ได้เฉพาะเอกสารที่ `completed` และมี `document_chunks` แล้ว

| Method | Endpoint | Success | คำอธิบาย |
|---|---|---|---|
| GET | `/api/v1/chat/sessions?document_id=` | 200 | รายการแชทของเอกสาร (เรียงล่าสุด) |
| POST | `/api/v1/chat/sessions` | 201 | เปิดแชทใหม่ (`document_id`, `title` ไม่บังคับ) |
| GET | `/api/v1/chat/sessions/{id}` | 200 | รายละเอียด + ข้อความทั้งหมด |
| DELETE | `/api/v1/chat/sessions/{id}` | 204 | ลบแชท (messages cascade) |
| POST | `/api/v1/chat/sessions/{id}/messages` | 201 | ถามคำถาม → ได้ `user_message` + `assistant_message` |

**Flow:** embed คำถาม (`RETRIEVAL_QUERY`) → cosine similarity กับ chunk ของเอกสาร (HNSW index)
→ เอา top-k 6 ที่ ≥ 0.60 → ประกอบ context พร้อมเลขหน้า → Gemini ตอบเป็น JSON
(`answer`, `used_sources`, `insufficient`) → map citation กลับเป็น chunk จริง

```json
{
  "session": { "id": "…", "title": "กำหนดส่งงาน…", "message_count": 2 },
  "user_message": { "role": "user", "content": "…", "citations": [] },
  "assistant_message": {
    "role": "assistant",
    "content": "ทีม operations ต้องอัปเดต incident runbook ภายในวันที่ 2027-02-01 [1]",
    "citations": [
      { "source_number": 1, "page_number": 1, "similarity": 0.7267,
        "snippet": "Quarterly operations review. …", "chunk_id": "…" }
    ],
    "model_name": "gemini-3.8-flash"
  }
}
```

- ถ้าไม่มี chunk ไหนผ่าน threshold → ตอบ `"ไม่พบข้อมูลนี้ในเอกสาร"` **โดยไม่เรียก Gemini** (ประหยัด quota และกันการเดา)
- ถ้า Gemini ประเมินว่า context ไม่พอ (`insufficient`) → ตอบข้อความเดียวกันและไม่แนบ citation
- คำถามตามบริบท (follow-up) ใช้ 2 user turn ล่าสุดช่วยตอน embed
- เอกสารที่ยังไม่พร้อม → `409 DOCUMENT_NOT_READY`; ยังไม่มีดัชนี → `409 DOCUMENT_NOT_INDEXED`
- AI ล่ม/โควตาหมด → `503 CHAT_AI_UNAVAILABLE` (ข้อความไทยฝั่ง UI)

> เอกสารที่ประมวลผลก่อน v1.1 ไม่มี chunk — รัน `python scripts/reindex_documents.py`
> (มี `--dry-run`, `--force`, `--document-id`) เพื่อสร้างดัชนีให้เอกสารเดิม

### Notifications (v1.2)

ทุก endpoint ต้องใช้ Bearer token และเห็นเฉพาะ notification ของผู้ใช้เอง

| Method | Endpoint | Success | คำอธิบาย |
|---|---|---|---|
| GET | `/api/v1/notifications?page=&page_size=&unread_only=` | 200 | List + `total` + `unread_count` |
| GET | `/api/v1/notifications/unread-count` | 200 | จำนวนที่ยังไม่อ่าน |
| POST | `/api/v1/notifications/{id}/read` | 200 | mark read (idempotent) |
| POST | `/api/v1/notifications/read-all` | 200 | `{"updated": n}` |

**รอบแจ้งเตือน (Bangkok):** 3 วันก่อนครบกำหนด (`due_3d`), 1 วันก่อน (`due_1d`), วันครบกำหนด (`due_today`)
สำหรับ task สถานะ `pending` / `in_progress` ที่มี `due_date`

- Celery Beat รัน `notifications.generate` ทุกวันเวลา `NOTIFICATION_DAILY_HOUR_BANGKOK` (default 08:00)
- `notify_date` = วันที่ (เวลาไทย) ที่สร้างแจ้งเตือน ใช้ร่วมกับ `(task_id, type, notify_date)` กันสร้างซ้ำ (INSERT … ON CONFLICT DO NOTHING)
- รันเองได้ด้วย `python scripts/run_notifications.py` (idempotent)
- เมื่อ task ถูกลบ → notification ของ task นั้นถูกลบตาม (CASCADE)

```json
{
  "items": [
    {
      "id": "…",
      "task_id": "…",
      "task_title": "เตรียมสไลด์ Demo ให้ลูกค้า ABC",
      "document_id": "…",
      "type": "due_today",
      "notify_date": "2026-12-10",
      "title": "งานครบกำหนดวันนี้",
      "body": "“เตรียมสไลด์ Demo ให้ลูกค้า ABC” มีกำหนดส่งวันที่ 10/12/2026",
      "due_date": "2026-12-10T16:59:59Z",
      "read_at": null,
      "created_at": "2026-12-10T01:58:00Z"
    }
  ],
  "page": 1,
  "page_size": 20,
  "total": 1,
  "unread_count": 1
}
```

- ไม่พบ notification หรือเป็นของผู้อื่น → `404 NOTIFICATION_NOT_FOUND`

---

## Project Structure

```text
Project1/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # health, auth, users, documents, tasks, chat, notifications routers
│   │   ├── core/            # config, logging, errors, security
│   │   ├── models/          # users, tokens, documents, summaries, tasks, chunks, chat, notifications
│   │   ├── schemas/         # Pydantic request/response models
│   │   ├── services/        # health, storage, auth, documents, pdf, gemini, embedding, rag, chat, task_*, notification
│   │   ├── workers/         # Celery app + Beat schedule + process_document_task + notification job
│   │   ├── database.py      # SQLAlchemy engine/session
│   │   └── main.py
│   ├── alembic/             # migrations (0001_auth … 0006_notifications)
│   ├── scripts/             # eval fixtures, eval_ai, reindex_documents, run_notifications
│   ├── tests/               # health + auth + documents + processing + tasks + rag + notifications
│   │   └── fixtures/        # 10 synthetic PDFs + ai_eval.json
│   ├── Dockerfile
│   ├── requirements.txt
│   └── pyproject.toml
├── frontend/
│   └── src/
│       ├── components/      # AppShell, PdfViewer, ChatPanel, TaskCard, dialogs, guards
│       ├── context/         # AuthContext (access token in memory)
│       ├── hooks/           # useHealth, useUnreadNotifications
│       ├── lib/             # error code → ข้อความไทย, วันที่/ตัวเลข format
│       ├── pages/           # Auth, Dashboard, Documents, DocumentDetail, Tasks, Notifications, SystemHealth, NotFound
│       ├── services/        # api client (refresh single-flight), auth, documents, tasks, chat, notifications
│       └── types/           # auth / documents / tasks / chat / notifications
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

Phase 1–8 มี **75 tests** ครอบคลุม liveness/readiness, error envelope, auth ทั้งหมด
(register, login, cookie, refresh rotation, reuse detection, logout, rate limit),
การจัดการเอกสาร (upload, magic bytes, ขนาด, จำนวนหน้า, quota 3 ระดับ,
list/detail/status/file/delete, ownership isolation, ชื่อไฟล์, stale timeout),
การประมวลผล PDF (text extraction, text layer ว่าง, Gemini parser, retry,
atomic claim, duplicate delivery, reprocess, summary isolation, enqueue failure),
task management (date normalization พ.ศ./timezone, structured output validation,
draft creation, confirm/bulk confirm, transition rules, ownership isolation,
reprocess draft cleanup, การลบเอกสารโดยคง task ที่ยืนยันแล้ว)
และ RAG chat (chunking/page boundary/overlap, index replace, similarity filter,
no-context guard, citation mapping, session CRUD, ownership, cascade delete, AI 503)
และ notifications (3/1/0 วัน, Bangkok calendar boundary, idempotent job, list/filter,
unread count, mark read/all, ownership, cascade, Beat schedule)
โดยใช้ฐานข้อมูลแยก `documind_test`, Redis DB 15 และ bucket แยก `documind-test-files`
Coverage ปัจจุบัน **93.1%** และ CI บังคับขั้นต่ำ **70%** ผ่าน `--cov-fail-under=70`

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
| 6 | Testing, CI/CD, deployment, portfolio docs | ✅ (เหลือ production deploy + Demo URL) |
| 7 | v1.1 RAG Chat with PDF (pgvector) | ✅ |
| 8 | v1.2 Automation Notifications (Celery Beat) | ✅ |
| 9 | Worker autostart + AI quota guard (หยุดเองเมื่อโควตาใกล้หมด) | ✅ |

---

## Known Limitations (v1.2)

- ไม่รองรับ PDF สแกน / ไม่มี OCR (เอกสารที่ `failed NO_TEXT_LAYER` จึงแชทไม่ได้)
- ไม่มี email verification
- Summary ไม่เก็บเวอร์ชันเก่า (reprocess = overwrite); chunk ถูก rebuild ทั้งชุดตอน reprocess
- อัปเดตสถานะด้วย polling ไม่ใช่ real-time
- คุณภาพ AI ขึ้นกับ text layer และภาษาของเอกสาร
- วันที่สัมพัทธ์ไม่ถูก resolve (ยึดหลัก "ห้ามเดา")
- RAG เป็น cross-lingual (ถามไทย/เอกสารอังกฤษได้) แต่ similarity อยู่ราว 0.60–0.75
  ถ้าคำถามกว้างเกินไปอาจตก threshold แล้วได้คำตอบ "ไม่พบข้อมูลนี้ในเอกสาร" (ตั้งใจให้ปลอดภัยไว้ก่อน)
- Chat เป็นแบบ sync ต่อคำถาม (ยังไม่ stream) และไม่มีความจำข้าม session
- Notification เป็น in-app เท่านั้น (ไม่มี email/SMS), รันวันละครั้ง และอัปเดตด้วย polling
- ถ้า job ไม่ได้รันในวันนั้น รอบที่ข้ามไปจะไม่ถูกย้อนหลัง (job จะสร้างเฉพาะรอบของวันปัจจุบัน)
- Demo สาธารณะมี quota จำกัดเพื่อคุมค่าใช้จ่าย
- เพดาน AI รายวันเป็นแบบ **ทั้งระบบ** (ใช้ API key เดียว) ไม่แยกตามผู้ใช้
- ขณะหยุดตามโควตา ผู้ใช้ยังอ่านเอกสาร/งาน/แชทเก่าได้ แต่สร้างใหม่ (อัปโหลด, ถามแชท, reprocess) ไม่ได้จนถึงเที่ยงคืนเวลาไทย

---

## แก้ปัญหาเบื้องต้น

| อาการ | สาเหตุที่พบบ่อย | วิธีแก้ |
|---|---|---|
| แชท/สรุปขึ้น **"AI ไม่พร้อมใช้งานชั่วคราว"** | `GEMINI_MODEL` ที่ตั้งไว้ไม่ตอบสนอง (โมเดลถูกเลิกให้บริการ หรือ preview บางตัวค้างเมื่อใช้ `responseSchema`) | เปลี่ยน `GEMINI_MODEL` ใน `.env` เป็นโมเดลที่ใช้งานได้ (ค่าเริ่มต้นใหม่: `gemini-3.8-flash`) แล้วรีสตาร์ท API |
| AI ใช้เวลานานผิดปกติ (> 1 นาที) | โมเดลใหม่มี "thinking" ในตัว | ตั้ง `GEMINI_TIMEOUT_SECONDS=120` (ค่าเริ่มต้นใหม่) หรือใช้ `gemini-3.5-flash-lite` ถ้ารับคุณภาพแบบเร็วได้ |
| ขึ้น **"โควตา AI ของวันนี้ใกล้หมด"** | ใช้ครบ `AI_DAILY_GENERATION_LIMIT` / `AI_DAILY_EMBEDDING_LIMIT` | รอเที่ยงคืนเวลาไทย (worker กลับมาเอง) หรือดูสถานะที่ `/system` |
| เอกสารค้าง `queued` นาน | worker ไม่ได้ทำงาน | `powershell -ExecutionPolicy Bypass -File scripts\dev.ps1 status` แล้ว `start` อีกครั้ง |
| หน้าเว็บเข้าไม่ได้ | API/frontend ไม่ได้เปิด | ดับเบิลคลิก `start_documind.cmd` หรือรัน `scripts\dev.ps1 start` |

จุดตรวจก่อนอื่นเสมอ:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\dev.ps1 status
Get-Content backend\logs\api.log -Tail 20        # chat_ai_error, gemini_transient_error
Get-Content backend\logs\worker.log -Tail 20     # งานเอกสาร
```

> หมายเหตุ: การเลือกโมเดลขึ้นกับบัญชี/ช่วงเวลา — ถ้าโมเดลหนึ่งใช้ไม่ได้ ให้ลองจากรายการที่ยังเปิดให้ใช้
> `GET https://generativelanguage.googleapis.com/v1beta/models?key=<API_KEY>` แล้วเลือกตัวที่ `supportedGenerationMethods` มี `generateContent`

---

## Security Notes

- `.env` ถูก ignore และต้องไม่ commit
- Access token เก็บใน memory ฝั่ง Frontend (ห้าม localStorage)
- Refresh token เก็บเป็น httpOnly cookie + hash ใน DB
- ไฟล์ PDF เก็บใน private bucket และเข้าถึงผ่าน endpoint ที่ตรวจสิทธิ์
- ห้าม log เนื้อหาเอกสาร, password, token หรือ API key
