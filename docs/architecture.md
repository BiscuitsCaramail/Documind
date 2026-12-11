# DocuMind AI — Architecture

เอกสารนี้อธิบายภาพรวมสถาปัตยกรรม ลำดับการประมวลผล และโครงสร้างฐานข้อมูลของ DocuMind AI v1.0
ใช้คู่กับ [`README.md`](../README.md) และ [`docs/ai-eval.md`](ai-eval.md)

---

## 1. System Architecture

```mermaid
flowchart LR
    subgraph Client["Browser"]
        UI["React 19 + TypeScript<br/>Vite + Tailwind + Router<br/>TanStack Query"]
    end

    subgraph API["FastAPI (Python 3.12)"]
        AUTH["/auth<br/>JWT + refresh cookie"]
        DOCS["/documents<br/>upload · list · file · delete"]
        TASKS["/tasks<br/>draft · confirm · CRUD"]
        HEALTH["/health · /health/ready"]
    end

    subgraph Worker["Celery Worker"]
        PROC["documents.process<br/>atomic claim"]
        PDF["PyMuPDF<br/>text layer check"]
        GEN["Gemini<br/>summary + action items"]
    end

    subgraph Data["Stateful services"]
        PG[("PostgreSQL 16<br/>users · documents<br/>summaries · tasks")]
        REDIS[("Redis 7<br/>broker · rate limit")]
        S3[("S3-compatible storage<br/>S3Mock dev / R2 prod<br/>PDF objects")]
    end

    GEMINI["Google Gemini API<br/>structured JSON output"]

    UI -->|"HTTPS / JSON"| API
    API --> PG
    API --> REDIS
    API --> S3
    API -->|"enqueue documents.process"| REDIS
    REDIS -->|"deliver job"| Worker
    PROC --> PG
    PROC --> S3
    PROC --> PDF
    PROC --> GEN
    GEN --> GEMINI
    API --- HEALTH
```

**หลักการสำคัญ**

| เรื่อง | วิธีที่ใช้ |
|---|---|
| Long-running AI งาน | ทำใน Celery worker ไม่บล็อก HTTP request |
| งานซ้ำ / duplicate delivery | Atomic claim `UPDATE ... WHERE status='queued' RETURNING ...` |
| ไฟล์ PDF | เก็บใน object storage, DB เก็บเฉพาะ metadata + `storage_key` |
| AI output | Gemini `responseSchema` + Pydantic validation ก่อนบันทึก |
| สิทธิ์เข้าถึง | ownership check ทุก endpoint; ข้อมูลคนอื่นตอบ `404` |
| ความลับ | `.env` ถูก ignore, เฉพาะ `.env.example` ที่ commit |
| เพดาน AI | Redis budget รายวัน (Bangkok) + pause flag; worker หยุดเมื่อชนเพดาน |

---

## 2. Upload & Processing Flow

```mermaid
sequenceDiagram
    autonumber
    participant U as User (Browser)
    participant A as FastAPI
    participant DB as PostgreSQL
    participant S3 as Object Storage
    participant R as Redis
    participant W as Celery Worker
    participant G as Gemini API

    U->>A: POST /documents (multipart PDF)
    A->>A: ตรวจ magic bytes, ขนาด, หน้า, quota
    A->>S3: PUT documents/{user_id}/{document_id}.pdf
    A->>DB: INSERT document (status=queued)
    A->>R: enqueue documents.process
    A-->>U: 202 {document_id, status=queued}

    R->>W: deliver job
    W->>DB: atomic claim (queued → processing)
    W->>S3: GET PDF bytes
    W->>W: PyMuPDF extract + text layer check
    alt ไม่มี text layer
        W->>DB: status=failed, error=NO_TEXT_LAYER
    else มีข้อความ
        W->>G: summary (structured JSON)
        G-->>W: summary + key_points
        W->>DB: UPSERT summary
        W->>G: extract action items (structured JSON)
        G-->>W: tasks[]
        W->>DB: replace draft tasks, status=completed
    end

    loop polling ทุก 2–3 วินาที
        U->>A: GET /documents/{id}/status
        A-->>U: queued | processing | completed | failed
    end
    U->>A: GET /documents/{id}/summary
    U->>A: GET /documents/{id}/tasks
    U->>A: POST /tasks/{id}/confirm
```

**Retry / failure policy**

| กรณี | ผลลัพธ์ |
|---|---|
| Gemini ตอบ `429/5xx` หรือ timeout | retry 30s → 120s → 300s |
| Gemini ตอบ `400/404` (model/permanent) | `failed` ทันที ไม่ retry |
|  worker ตายกลางงาน | งานถูก redeliver; claim เดิมหมดอายุตาม `PROCESSING_TIMEOUT_MINUTES` |
| enqueue ไม่ได้ | `failed QUEUE_TIMEOUT` |
| PDF ผิดรูป / ใส่รหัส | `INVALID_PDF` |
| ข้อความน้อยกว่า `MIN_TEXT_LENGTH` | `NO_TEXT_LAYER` |

---

## 3. ER Diagram

```mermaid
erDiagram
    USERS ||--o{ REFRESH_TOKENS : "has"
    USERS ||--o{ DOCUMENTS : "owns"
    USERS ||--o{ TASKS : "owns"
    DOCUMENTS ||--o| SUMMARIES : "has one"
    DOCUMENTS ||--o{ TASKS : "produces drafts"
    DOCUMENTS ||--o{ DOCUMENT_CHUNKS : "indexed as"
    DOCUMENTS ||--o{ CHAT_SESSIONS : "chat about"
    CHAT_SESSIONS ||--o{ CHAT_MESSAGES : "contains"
    USERS ||--o{ NOTIFICATIONS : "receives"
    TASKS ||--o{ NOTIFICATIONS : "triggers"

    USERS {
        uuid id PK
        varchar name
        citext email UK
        text password_hash
        timestamptz created_at
        timestamptz updated_at
    }

    REFRESH_TOKENS {
        uuid id PK
        uuid user_id FK
        varchar token_hash UK
        timestamptz expires_at
        timestamptz revoked_at
        uuid replaced_by
        timestamptz created_at
    }

    DOCUMENTS {
        uuid id PK
        uuid user_id FK
        varchar filename
        text storage_key UK
        varchar status
        int page_count
        bigint file_size
        varchar mime_type
        varchar error_code
        text error_message
        int attempt_count
        timestamptz processing_started_at
        timestamptz processed_at
        timestamptz created_at
        timestamptz updated_at
    }

    SUMMARIES {
        uuid id PK
        uuid document_id FK,UK
        text summary
        jsonb key_points
        varchar model_name
        timestamptz created_at
        timestamptz updated_at
    }

    TASKS {
        uuid id PK
        uuid user_id FK
        uuid document_id FK "nullable, ON DELETE SET NULL"
        varchar title
        text description
        varchar priority "low|medium|high"
        timestamptz due_date
        varchar status "draft|pending|in_progress|done|cancelled"
        int source_page
        timestamptz confirmed_at
        timestamptz completed_at
        timestamptz created_at
        timestamptz updated_at
    }

    DOCUMENT_CHUNKS {
        uuid id PK
        uuid document_id FK
        uuid user_id FK
        int chunk_index "UK with document_id"
        int page_number
        text content
        vector embedding "vector(1536)"
        timestamptz created_at
    }

    CHAT_SESSIONS {
        uuid id PK
        uuid user_id FK
        uuid document_id FK
        varchar title
        timestamptz created_at
        timestamptz updated_at
    }

    CHAT_MESSAGES {
        uuid id PK
        uuid session_id FK
        varchar role "user|assistant"
        text content
        jsonb citations
        varchar model_name
        timestamptz created_at
    }

    NOTIFICATIONS {
        uuid id PK
        uuid user_id FK
        uuid task_id FK
        varchar type "due_3d|due_1d|due_today"
        date notify_date "UK with task_id + type"
        varchar title
        text body
        timestamptz read_at
        timestamptz created_at
    }
```

**ข้อกำหนดที่สำคัญ**

- `documents.user_id` → `ON DELETE CASCADE` (ลบผู้ใช้ = ลบเอกสาร)
- `tasks.user_id` → `ON DELETE CASCADE`
- `tasks.document_id` → `ON DELETE SET NULL` เพื่อให้ task ที่ยืนยันแล้วอยู่ต่อได้หลังลบเอกสาร
- `summaries.document_id` → `ON DELETE CASCADE` (1 เอกสารมี summary ได้ 1 รายการ)
- `tasks.status` และ `tasks.priority` มี CHECK constraint
- index: `(user_id, status, due_date)`, `(document_id)`, `documents(user_id, created_at DESC)`, `documents(status)`
- `document_chunks` → `ON DELETE CASCADE` จากทั้ง `documents` และ `users`;
  unique `(document_id, chunk_index)`; HNSW index บน `embedding` ด้วย `vector_cosine_ops`
- `chat_sessions.document_id` / `chat_messages.session_id` → `ON DELETE CASCADE`
  (ลบเอกสาร = ลบ chunks + แชททั้งหมดของเอกสารนั้น)
- `document_chunks.embedding` ต้องเป็น `vector(1536)` ตาม `EMBEDDING_DIMENSION`
  — เปลี่ยนมิติต้องสร้าง migration ใหม่และ reindex ทั้งหมด
- `notifications.task_id` / `notifications.user_id` → `ON DELETE CASCADE`
  (ลบ task = ลบ reminder ของ task นั้น; ลบ user = ลบทั้งหมด)
- unique `notifications (task_id, type, notify_date)` กันแจ้งซ้ำ; index
  `(user_id, read_at, created_at)` สำหรับ list/unread count

### 3.1 RAG query flow (v1.1)

```mermaid
sequenceDiagram
    participant UI as Chat UI
    participant API as POST /chat/sessions/{id}/messages
    participant DB as PostgreSQL + pgvector
    participant G1 as Gemini Embedding
    participant G2 as Gemini (chat)

    UI->>API: question (≤ 2,000 chars)
    API->>DB: load session + last 6 messages
    API->>G1: embed(2 recent user turns + question)
    API->>DB: ORDER BY embedding <=> query LIMIT 6 (similarity ≥ 0.60)
    alt no chunk passes threshold
        API-->>UI: "ไม่พบข้อมูลนี้ในเอกสาร" (no Gemini call)
    else has context
        API->>G2: grounded prompt + numbered context + history
        G2-->>API: JSON {answer, used_sources, insufficient}
        API->>DB: save user + assistant messages (citations = real chunks)
        API-->>UI: answer + citation chips (page numbers)
    end
```

### 3.2 Notification flow (v1.2)

```mermaid
sequenceDiagram
    participant Beat as Celery Beat (daily 08:00 BKK)
    participant Worker as Celery Worker
    participant DB as PostgreSQL
    participant UI as Notifications UI

    Beat->>Worker: notifications.generate
    Worker->>DB: SELECT tasks pending/in_progress
    Note over Worker,DB: due_date::date AT TIME ZONE 'Asia/Bangkok'<br/>IN (today, today+1, today+3)
    Worker->>DB: INSERT notifications ... ON CONFLICT DO NOTHING
    Worker-->>Beat: {created, skipped, date}

    UI->>DB: GET /notifications (+ unread badge poll 60s)
    UI->>DB: POST /notifications/{id}/read
    UI->>DB: POST /notifications/read-all
```

- `notify_date` = วันที่รัน (Asia/Bangkok); unique `(task_id, type, notify_date)` ทำให้ job
  รันซ้ำในวันเดียวไม่สร้างรายการซ้ำ
- ถ้า job ไม่ได้รันในวันนั้น รอบที่ข้ามจะไม่ถูกสร้างย้อนหลัง

### 3.3 AI quota guard (v1.2 automation)

```mermaid
flowchart TD
    CALL["API / Worker calls Gemini"] --> CONS["quota_service.consume(kind)"]
    CONS -->|"paused?"| BLOCK["raise AI_QUOTA_EXHAUSTED (503)"]
    CONS -->|"under limit"| SEND["send request"]
    CONS -->|"crosses limit"| TRIP["trip(): pause + marker (TTL to midnight BKK)"]
    SEND -->|"429 from provider"| TRIP
    TRIP --> SUP["supervisor: stop celery worker"]
    SUP -->|"next Bangkok day"| REQ["re-enqueue queued docs + clear pause"]
    REQ --> START["worker started again"]
```

- counter แยก `generation` (summary/tasks/chat) และ `embedding` (ต่อข้อความ)
- เอกสารที่ถูกตัดกลางทางกลับเป็น `queued` ด้วย `attempt_count = 0` (ไม่กิน retry)
- ระหว่าง pause ไม่ตัดสิน `QUEUE_TIMEOUT` และไม่รับอัปโหลดใหม่
- Celery Beat (notifications) ไม่เรียก AI จึงไม่หยุดตามรอบ pause

---

## 4. Task Lifecycle

```mermaid
stateDiagram-v2
    [*] --> draft: worker สร้างจาก AI
    draft --> pending: POST /tasks/{id}/confirm
    draft --> cancelled: PATCH status=cancelled
    pending --> in_progress: PATCH status=in_progress
    pending --> done: PATCH status=done
    pending --> cancelled: PATCH status=cancelled
    in_progress --> done: PATCH status=done
    in_progress --> cancelled: PATCH status=cancelled
    done --> in_progress: reopen
    cancelled --> pending: reopen
    draft --> [*]: DELETE
```

- `POST /tasks` (สร้างเอง) เริ่มที่ `pending` และไม่ต้อง confirm
- `draft → done` หรือ `draft → in_progress` โดยตรงถูก reject ด้วย `422 INVALID_STATUS_TRANSITION`
- `done` ตั้ง `completed_at`; การ reopen ล้าง `completed_at`
- Reprocess เอกสาร: ลบเฉพาะ `draft` ของเอกสารนั้นแล้วสร้างชุดใหม่; task ที่ `confirmed`/`pending` ขึ้นไปไม่ถูกแตะ

---

## 5. Security Boundaries

| ชั้น | มาตรการ |
|---|---|
| Password | Argon2 hash (pwdlib) |
| Access token | JWT HS256 อายุ 15 นาที เก็บใน memory ฝั่ง client |
| Refresh token | opaque token ใน HttpOnly cookie, rotate ทุกครั้ง, ตรวจจับ reuse แล้ว revoke ทั้ง family |
| Rate limit | Redis fixed-window ต่อ IP (login 5/นาที, refresh 10/นาที) |
| File upload | ตรวจ magic bytes + MIME + ขนาด + จำนวนหน้า + quota 3 ระดับ |
| Object key | `documents/{user_id}/{document_id}.pdf` — เดาไม่ได้และผูกเจ้าของ |
| Ownership | query ด้วย `user_id` ทุกครั้ง; ไม่พบหรือไม่ใช่เจ้าของ → `404` |
| AI prompt injection | prompt ระบุชัดว่าให้สรุป/สกัดจากเอกสารเท่านั้น และ output ต้องผ่าน schema |

---

## 6. Related Documents

- [`README.md`](../README.md) — ภาพรวมโปรเจกต์ วิธีติดตั้ง และ API
- [`docs/ai-eval.md`](ai-eval.md) — ผลประเมินคุณภาพ AI จาก fixtures 10 ไฟล์
- [`docs/deployment.md`](deployment.md) — production checklist และขั้นตอน deploy
- [`HANDOFF.md`](../HANDOFF.md) — บันทึกการทำงานแต่ละ Phase
