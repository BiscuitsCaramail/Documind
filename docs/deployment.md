# DocuMind AI — Deployment Guide

คู่มือ deploy v1.2 ขึ้น production แบบ step-by-step พร้อม checklist ตามแผนข้อ 13.2
ตัวอย่างใช้สแตกฟรี-tier ที่เหมาะกับ portfolio:

| ส่วน | บริการที่แนะนำ | หมายเหตุ |
|---|---|---|
| Frontend | Vercel (หรือ Cloudflare Pages) | static build จาก Vite |
| API | Render Web Service (Docker) | รัน Alembic ก่อน start |
| Worker | Render Background Worker (Docker เดียวกัน) | คำสั่ง Celery worker |
| Beat | Render Background Worker (Docker เดียวกัน) | คำสั่ง Celery beat (หรือ cron รายวัน) |
| PostgreSQL | Neon (หรือ Render Postgres) | ต้องมี `gen_random_uuid()` = pgcrypto/pg13+ และ `vector` |
| Redis | Upstash (`rediss://`) | Celery broker + rate limit |
| Object storage | Cloudflare R2 (S3-compatible) | bucket private |

> ทุกค่าที่เป็นความลับให้ตั้งใน dashboard ของ platform ห้าม commit ลง repo

---

## 1. Pre-deploy Checklist

- [ ] `APP_ENV=production`, `DEBUG=false`
- [ ] `JWT_SECRET` สุ่ม ≥ 32 bytes (`python -c "import secrets; print(secrets.token_urlsafe(48))"`)
- [ ] `APP_SECRET_KEY` สุ่มแยกจาก `JWT_SECRET`
- [ ] `COOKIE_SECURE=true` และ `COOKIE_DOMAIN` ตรงกับโดเมนจริง (หรือเว้นว่างถ้า host-only)
- [ ] `FRONTEND_ORIGIN` เป็นโดเมนจริง เช่น `https://documind.vercel.app`
- [ ] `DATABASE_URL` ชี้ production Postgres (`postgresql+psycopg://...?...sslmode=require`)
- [ ] `REDIS_URL` เป็น `rediss://` (Upstash)
- [ ] `S3_*` ชี้ R2, bucket private
- [ ] `GEMINI_API_KEY` ของ production (แยกจาก dev ถ้าเป็นไปได้)
- [ ] `ALLOW_PUBLIC_SIGNUP=false` ถ้าไม่อยากให้คนนอกสมัคร (demo portfolio อาจเปิด)
- [ ] รัน `alembic upgrade head` ก่อน API เริ่มรับ traffic
- [ ] Health check ของ platform ชี้ `/api/v1/health/ready`
- [ ] ตั้ง budget alert ที่ Gemini/R2 เพื่อกันค่าใช้จ่าย

---

## 2. Provision Services

### 2.1 PostgreSQL (Neon)

1. สร้าง project → database `documind`
2. คัดลอก connection string แล้วแปลงเป็น driver ของโปรเจกต์:
   `postgresql+psycopg://USER:PASSWORD@HOST/DBNAME?sslmode=require`
3. ตรวจว่า extension `pgcrypto` ใช้ได้ (migration ใช้ `gen_random_uuid()`)
4. ตรวจว่า extension **`vector` (pgvector)** ใช้ได้ — migration `0005_rag` รัน
   `CREATE EXTENSION IF NOT EXISTS vector` (Neon/Render รองรับ; ถ้า self-host
   ใช้ image `pgvector/pgvector:pg16` แทน `postgres:16`) และต้องการสิทธิ์สร้าง index แบบ HNSW

### 2.2 Redis (Upstash)

1. สร้าง Redis database ใน region ใกล้ API
2. คัดลอก `rediss://default:PASSWORD@HOST:PORT`
3. ใช้ DB 0 สำหรับทั้ง broker และ rate limit (เหมือน dev)

### 2.3 Object storage (Cloudflare R2)

1. สร้าง bucket `documind-files` (private)
2. สร้าง API token แบบ Object Read & Write
3. เก็บค่า:
   - `S3_ENDPOINT_URL=https://<account_id>.r2.cloudflarestorage.com`
   - `S3_REGION=auto`
   - `S3_ACCESS_KEY` / `S3_SECRET_KEY`
   - `S3_BUCKET=documind-files`
4. (optional) lifecycle rule ลบ object ที่ไม่ได้ใช้ตามนโยบาย retention

### 2.4 Gemini API

1. สร้าง API key ใน Google AI Studio
2. ตรวจว่า `GEMINI_MODEL` ที่ตั้งยังเปิดให้ใช้กับ key นั้น
   (ค่าปัจจุบัน `gemini-3.8-flash` — ต้องรองรับ `responseSchema` และตอบภายใน `GEMINI_TIMEOUT_SECONDS`;
   `gemini-3.5-flash` เคยใช้ได้แต่ปัจจุบัน timeout, `gemini-3-flash-preview` ค้างเมื่อส่ง schema)

---

## 3. Deploy Backend (Render)

โปรเจกต์มี `backend/Dockerfile` ที่ใช้ได้ทั้ง API และ worker

### 3.1 API Web Service

- **Environment:** Docker
- **Dockerfile path:** `backend/Dockerfile`
- **Docker build context:** repository root (เพราะ Dockerfile COPY จาก `backend/...`)
- **Health check path:** `/api/v1/health/ready`
- **Start command:**

```bash
sh -c "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT --no-access-log"
```

- **Environment variables:** ตาม `.env.example` โดยใช้ค่าจริง (ดูข้อ 4)

### 3.2 Worker Background Worker

- ใช้ image/Dockerfile เดียวกัน
- **Start command:**

```bash
celery -A app.workers.celery_app.celery_app worker --loglevel=INFO --concurrency=1
```

- ใส่ env ชุดเดียวกับ API (ต้องมี `DATABASE_URL`, `REDIS_URL`, `S3_*`, `GEMINI_*`)
- ไม่ต้อง expose port และไม่ต้อง health check HTTP
- Worker จะ **หยุดรับงานชั่วคราวเอง** เมื่อโควตา AI รายวันหมด (`AI_QUOTA_EXHAUSTED`):
  งานจะถูกปล่อยกลับเป็น `queued` ไม่นับเป็น attempt และประมวลผลต่อในรอบถัดไป
  — บน production ไม่ต้องมี supervisor; platform จะ restart worker ให้เอง
  (งานที่ค้างจะถูกหยิบเมื่อ worker กลับมา หรือเมื่อผู้ใช้กด reprocess)
- `GET /api/v1/health/ai-quota` ใช้ดูโควตาทั้งระบบได้ (ไม่ต้อง auth)

### 3.3 Celery Beat (v1.2)

- ใช้ image เดียวกันและ env ชุดเดียวกับ worker
- **Start command:**

```bash
celery -A app.workers.celery_app.celery_app beat --loglevel=INFO
```

- Beat ส่งงาน `notifications.generate` วันละครั้งตาม `NOTIFICATION_DAILY_HOUR_BANGKOK`
  (default 08:00 เวลาไทย = 01:00 UTC); ต้องมี worker รันอยู่เพื่อประมวลผล
- ไม่ต้อง expose port; ถ้า platform ไม่รองรับ process ค้าง ใช้ cron job รายวันเรียก
  `python scripts/run_notifications.py` แทนได้ (idempotent)

### 3.4 Migration

- API start command รัน `alembic upgrade head` อัตโนมัติแล้ว
- ถ้า platform ไม่รองรับ start command แบบ `sh -c` ให้ทำ release command แยก
  หรือรัน one-off job:

```bash
alembic upgrade head
```

- หลัง deploy v1.1 ครั้งแรก ให้ backfill ดัชนีของเอกสารที่ประมวลผลไว้ก่อนหน้า:

```bash
python scripts/reindex_documents.py --dry-run   # ดูว่าจะทำอะไร
python scripts/reindex_documents.py             # สร้าง chunks + embeddings
```

- `EMBEDDING_DIMENSION` ต้องตรงกับ `vector(1536)` ใน migration; ถ้าเปลี่ยนโมเดล/มิติ
  ต้องเขียน migration แปลงคอลัมน์และ reindex ทั้งหมด (`--force`)

---

## 4. Production Environment Variables

```env
# App
APP_ENV=production
DEBUG=false
APP_SECRET_KEY=<random 48+ chars>
FRONTEND_ORIGIN=https://<frontend-domain>
ALLOW_PUBLIC_SIGNUP=true

# Auth
JWT_ALGORITHM=HS256
JWT_SECRET=<random 48+ chars>
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7
COOKIE_SECURE=true
COOKIE_DOMAIN=
RATE_LIMIT_LOGIN_PER_MINUTE=5
RATE_LIMIT_REFRESH_PER_MINUTE=10

# Database / Queue
DATABASE_URL=postgresql+psycopg://<user>:<pass>@<host>/<db>?sslmode=require
REDIS_URL=rediss://default:<pass>@<host>:<port>

# AI
GEMINI_API_KEY=<key>
GEMINI_MODEL=gemini-3.8-flash
GEMINI_TIMEOUT_SECONDS=120
MAX_SUMMARY_CHARS=60000

# RAG
EMBEDDING_MODEL=gemini-embedding-001
EMBEDDING_DIMENSION=1536

# Notifications
NOTIFICATION_DAILY_HOUR_BANGKOK=8

# AI quota guard (shared by API + worker; paused until Bangkok midnight)
AI_DAILY_GENERATION_LIMIT=15
AI_DAILY_EMBEDDING_LIMIT=200

# Storage
S3_ENDPOINT_URL=https://<account_id>.r2.cloudflarestorage.com
S3_REGION=auto
S3_ACCESS_KEY=<key>
S3_SECRET_KEY=<secret>
S3_BUCKET=documind-files

# Limits
MAX_UPLOAD_SIZE_MB=20
MAX_PDF_PAGES=100
MIN_TEXT_LENGTH=50
DAILY_FILE_QUOTA=10
DAILY_PAGE_QUOTA=200
GLOBAL_DAILY_FILE_QUOTA=100
PROCESSING_TIMEOUT_MINUTES=15
QUEUE_TIMEOUT_MINUTES=30
MAX_JOB_ATTEMPTS=3
```

---

## 5. Deploy Frontend (Vercel)

1. Import repository → **Root Directory:** `frontend`
2. Framework preset: **Vite**
3. Build command: `npm run build` / Output: `dist`
4. Environment variable:

```env
VITE_API_BASE_URL=https://<api-domain>/api/v1
```

5. Deploy แล้วนำโดเมนไปใส่ `FRONTEND_ORIGIN` ฝั่ง API
6. ตรวจ CORS: เปิด frontend → ต้องเห็นสถานะ services เป็น `ok`

> `VITE_*` ถูกฝังตอน build — ถ้าเปลี่ยน API URL ต้อง redeploy frontend

---

## 6. Post-deploy Smoke Test

ทำตามลำดับนี้บน production จริง:

```bash
# 1. readiness
curl -sS https://<api-domain>/api/v1/health/ready

# 2. สมัคร + login (เก็บ cookie)
curl -sS -c cookies.txt -X POST https://<api-domain>/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"name":"Smoke Test","email":"smoke@example.com","password":"StrongPass123!"}'

curl -sS -c cookies.txt -X POST https://<api-domain>/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"smoke@example.com","password":"StrongPass123!"}'
```

จากนั้นใน UI:

1. อัปโหลด PDF ที่มี text layer
2. รอสถานะ `completed` แล้วเปิด summary
3. ตรวจ task drafts → confirm 1 รายการ
4. reprocess → drafts ต้องไม่ทวีคูณ และ task ที่ confirm แล้วยังอยู่
5. ลบเอกสาร → task ที่ confirm แล้วต้องอยู่ต่อด้วย `document_id = null`
6. อัปโหลด PDF สแกน → ต้องได้ `NO_TEXT_LAYER`

---

## 7. Observability & Operations

| เรื่อง | แนวทาง |
|---|---|
| Logs | ดูจาก Render dashboard; ทุก request มี `X-Request-ID` |
| Worker ค้าง | ตรวจ `PROCESSING_TIMEOUT_MINUTES`; งานที่ค้างจะถูก reset เมื่อมี request ถามสถานะ |
| Queue ยาว | เพิ่ม worker concurrency (ระวัง rate limit Gemini) |
| AI 503 | retry policy จัดการเอง; ถ้าเกิน max → `failed` พร้อม error code |
| AI 404 model | เปลี่ยน `GEMINI_MODEL` แล้ว redeploy worker |
| AI quota (ของเรา) | ดู `GET /api/v1/health/ai-quota`; ถ้า `paused=true` ระบบจะกลับมาเองหลังเที่ยงคืนไทย (log: `quota_paused`) |
| AI 429 จาก provider | ระบบ trip ให้ทันที (`reason=provider_429`); ตรวจ billing/plan ก่อนเพิ่มเพดาน |
| Redis ล่ม | quota guard จะ fail-open (ยอมให้ยิง AI ต่อ) เพื่อไม่ให้ทั้งระบบล่ม — ยังมี 429 จาก provider เป็นด่านสุดท้าย |
| DB backup | เปิด automatic backup ของ Neon/Render |
| Cost | ตั้ง alert ที่ Gemini + R2; จำกัด quota รายวันผ่าน env |

---

## 8. Rollback

1. Render: เลือก revision ก่อนหน้า → **Rollback**
2. Frontend: Vercel → Deployments → Promote previous build
3. Database: Alembic downgrade เฉพาะเมื่อ migration นั้นย้อนกลับได้
   และมี backup ล่าสุดแล้วเท่านั้น

---

## 9. GitHub Repository Setup

ถ้ายังไม่มี remote:

```bash
git remote add origin https://github.com/<user>/<repo>.git
git branch -M main
git push -u origin main
```

หลัง push แล้ว GitHub Actions จะรัน `.github/workflows/ci.yml`
และ badge ใน README จะแสดงสถานะจริง (แก้ `<user>/<repo>` ให้ตรง)
