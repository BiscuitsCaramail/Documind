# AI Quality Evaluation

สถานะ: **รอ quota ของ Gemini รอบถัดไป** (free tier หมดระหว่างการรัน — 2026-12-09)

## วิธีรัน

```powershell
cd backend
.\.venv\Scripts\python.exe scripts\eval_ai.py --write-doc
```

ตัวเลือก:

```powershell
# รันเฉพาะบาง fixture (ประหยัด quota)
.\.venv\Scripts\python.exe scripts\eval_ai.py --only "01,04"

# เว้นจังหวะระหว่าง call มากขึ้น
.\.venv\Scripts\python.exe scripts\eval_ai.py --pause 5
```

สคริปต์จะ:

1. อ่าน fixtures 10 ไฟล์จาก `backend/tests/fixtures/pdfs/`
2. เรียก Gemini จริง 2 ครั้งต่อไฟล์ (summary + task extraction)
3. เทียบค่าที่สกัดได้กับ ground truth ใน `backend/tests/fixtures/ai_eval.json`
4. เขียนผลดิบที่ `tmp/ai_eval_result.json`
5. เขียนรายงานนี้ใหม่เมื่อใส่ `--write-doc`

## Fixtures

| ไฟล์ | ลักษณะ |
|---|---|
| `01_simple.pdf` | ข้อความปกติ 1 หน้า มี 1 deadline |
| `02_multipage.pdf` | 10 หน้า มี 2 deadline |
| `03_action_items.pdf` | Action Items ชัดเจน 3 รายการ |
| `04_no_deadline.pdf` | มี action แต่ไม่มี deadline |
| `05_no_actions.pdf` | ไม่มี action items |
| `06_scanned.pdf` | ไม่มี text layer → ต้อง reject |
| `07_long_context.pdf` | ข้อความยาวเกิน context ปกติ |
| `08_buddhist_year.pdf` | วันที่ พ.ศ. ต้องแปลงเป็น ค.ศ. |
| `09_relative_date.pdf` | วันที่สัมพัทธ์ → ต้องเป็น null |
| `10_mixed_language.pdf` | ไทยผสมอังกฤษ |

ground truth เก็บ `keywords_any` หลายภาษา เพราะ prompt สั่งให้เขียน title/description เป็นภาษาไทย
จึงต้องจับคู่กับคำแปลไทยได้ด้วย และมี fallback จับคู่ด้วย `due_date` เมื่อ keyword ไม่ตรง

## เกณฑ์ผ่าน (แผนข้อ 11.2)

| Metric | Target |
|---|---|
| Action item recall | ≥ 80% |
| False positive rate | ≤ 10% |
| Deadline hallucinations | 0 |
| Buddhist year conversion | 100% |
| Structured JSON valid | 100% |
| Scanned PDF rejection | 100% |

## ผลล่าสุด

ยังไม่มีผลที่สมบูรณ์ เพราะ free-tier quota ของ `gemini-3.5-flash`
(20 requests/วัน) หมดระหว่างรันเต็มรอบ ต้องรอ quota reset หรือใช้ key ที่มี billing

ผลบางส่วนจากการรัน 2 fixtures แรก (ก่อน quota หมด):

| Fixture | Expected | Matched | False positives |
|---|---|---|---|
| `01_simple.pdf` | 2 | 2 | 0 |
| `04_no_deadline.pdf` | 2 | 1 | 1 |

การจับคู่รอบนั้นยังใช้ keyword ภาษาอังกฤษอย่างเดียว ทำให้ task ที่ AI แปลเป็นไทยไม่ถูกจับคู่
จึงได้เพิ่ม `keywords_any` และ fallback ด้วย `due_date` แล้ว (ยังไม่ได้รันยืนยันกับ quota ใหม่)
