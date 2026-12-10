# AI Quality Evaluation

- **Run date:** 2026-12-10
- **Model:** see `GEMINI_MODEL` in `.env` (currently `gemini-3.5-flash`)
- **Fixtures:** `backend/tests/fixtures/pdfs/` + `backend/tests/fixtures/ai_eval.json`
- **Script:** `backend/scripts/eval_ai.py`

## Automated metrics

| Metric | Target | Result |
|---|---|---|
| Action item recall | ≥ 80% | 100.0% |
| False positive rate | ≤ 10% | 0.0% |
| Deadline hallucinations | 0 | 0 |
| Buddhist year conversion | 100% | 100% |
| Structured JSON valid | 100% | 100% |
| Scanned PDF rejection | 100% | 1/1 |

**ผลรวม:** ผ่านเกณฑ์ทุกข้อ (รัน 2026-12-10, โมเดล `gemini-3.5-flash`, 20 AI calls)
ระหว่างรันมี `429` หนึ่งครั้งที่ `01_simple.pdf` แล้ว retry สำเร็จตาม policy (20s)

## Per-fixture results

| Fixture | Expected | Matched | Extracted | False positives |
|---|---|---|---|---|
| `01_simple.pdf` | 2 | 2 | 2 | 0 |
| `02_multipage.pdf` | 2 | 2 | 2 | 0 |
| `03_action_items.pdf` | 3 | 3 | 3 | 0 |
| `04_no_deadline.pdf` | 2 | 2 | 2 | 0 |
| `05_no_actions.pdf` | 0 | 0 | 0 | 0 |
| `06_scanned.pdf` | — | — | — | — |
| `07_long_context.pdf` | 1 | 1 | 1 | 0 |
| `08_buddhist_year.pdf` | 2 | 2 | 2 | 0 |
| `09_relative_date.pdf` | 2 | 2 | 2 | 0 |
| `10_mixed_language.pdf` | 2 | 2 | 2 | 0 |

## Manual summary quality (1–5)

> ให้คะแนนโดยคนอ่านเทียบกับต้นฉบับ: 5 = ตรงและครบ, 1 = ไม่ตรง/แต่งข้อมูล

| Fixture | Score | Notes |
|---|---|---|
| `01_simple.pdf` | _pending_ | |
| `02_multipage.pdf` | _pending_ | |
| `03_action_items.pdf` | _pending_ | |
| `04_no_deadline.pdf` | _pending_ | |
| `05_no_actions.pdf` | _pending_ | |
| `07_long_context.pdf` | _pending_ | |
| `08_buddhist_year.pdf` | _pending_ | |
| `09_relative_date.pdf` | _pending_ | |
| `10_mixed_language.pdf` | _pending_ | |

## Extracted summaries and tasks

### `01_simple.pdf` — PDF ข้อความปกติ 1 หน้า

**Summary:** นี่คือบันทึกการเริ่มต้นโครงการ (Project kickoff notes) ของทีมงาน ทีมงานมีกำหนดจะจัดทำ project charter ให้แล้วเสร็จภายในวันที่ 2027-01-15 นอกจากนี้ design lead จะนำเสนอ wireframes ให้กับ stakeholders ได้รับทราบ การประชุมได้จบลงด้วยการทบทวน delivery calendar ร่วมกัน

**Key points:**
- ทีมงานจะจัดทำ project charter ให้แล้วเสร็จภายในวันที่ 2027-01-15
- design lead จะแชร์ wireframes ให้กับ stakeholders
- การประชุมจบลงด้วยการทบทวน delivery calendar

**Extracted tasks:**
- `medium` จัดทำ project charter — due: 2027-01-15, page: 1
- `medium` แชร์ wireframes ให้กับผู้มีส่วนได้ส่วนเสีย — due: None, page: 1

### `02_multipage.pdf` — PDF หลายหน้า (10 หน้า)

**Summary:** เอกสารนี้บันทึกข้อมูลเกี่ยวกับ Quarterly operations review โดยกำหนดให้ทีม operations ต้องอัปเดต incident runbook ภายในวันที่ 2027-02-01. ในส่วนของระบบและ release ปัจจุบันประกอบด้วย document intake flow, processing queue และ review screen รวมถึง dashboard ที่แสดง service health, recent documents และ open work items ของแต่ละทีม. Platform มีการจัดเก็บ audit trail สำหรับการอัปโหลด เหตุการณ์ประมวลผล และการตัดสินใจรีวิว โดยมี retention rules ระบุอยู่ใน operations handbook ซึ่งได้รับการสอบทานทุกไตรมาส. ในช่วงการประชุม ทีมได้มีการหารือเกี่ยวกับ capacity planning, support coverage และ training schedule โดยไม่มีการเปลี่ยนแปลงการตัดสินใจใดๆ. สำหรับ Security review ทางทีม security จะดำเนินการ access review ให้เสร็จสิ้นภายในวันที่ 2027-02-28.

**Key points:**
- ทีม operations ต้องอัปเดต incident runbook ภายในวันที่ 2027-02-01
- Release ปัจจุบันประกอบด้วย document intake flow, processing queue และ review screen
- Dashboard แสดง service health, recent documents และ open work items สำหรับแต่ละทีม
- Platform เก็บรวบรวม audit trail สำหรับการอัปโหลด เหตุการณ์ประมวลผล และการตัดสินใจรีวิว
- Retention rules ถูกบันทึกไว้ใน operations handbook และทบทวนทุกไตรมาส
- ทีม security มีกำหนดดำเนินการ access review ให้เสร็จสิ้นภายในวันที่ 2027-02-28

**Extracted tasks:**
- `medium` อัปเดต incident runbook — due: 2027-02-01, page: 1
- `medium` ดำเนินการ access review ให้เสร็จสิ้น — due: 2027-02-28, page: 10

### `03_action_items.pdf` — PDF มี Action Items ชัดเจน

**Summary:** การประชุม delivery meeting ได้สรุปข้อตกลงเกี่ยวกับ action items ต่างๆ Engineering จะทำการส่งมอบ beta build ภายในวันที่ 2027-03-15 ทางด้าน Marketing จะต้องจัดเตรียม launch campaign ให้พร้อมภายในวันที่ 2027-04-01 นอกจากนี้ Finance จะต้องส่ง budget report ภายในวันที่ 2027-03-31

**Key points:**
- Engineering จะส่งมอบ beta build ภายในวันที่ 2027-03-15
- Marketing จะเตรียม launch campaign ภายในวันที่ 2027-04-01
- Finance ต้องส่ง budget report ภายในวันที่ 2027-03-31

**Extracted tasks:**
- `medium` ทีม Engineering ส่งมอบเบต้าบิลด์ — due: 2027-03-15, page: 1
- `medium` ทีม Marketing จัดเตรียมแคมเปญเปิดตัว — due: 2027-04-01, page: 1
- `medium` ฝ่าย Finance ยื่นรายงานงบประมาณ — due: 2027-03-31, page: 1

### `04_no_deadline.pdf` — PDF ไม่มี Deadline

**Summary:** เอกสารนี้เป็นบันทึกเกี่ยวกับ Support process. ทีม Support มีหน้าที่จัดทำเอกสารเกี่ยวกับ Escalation process. ทางด้าน Product manager จะทำการนัดหมาย Customer interview. งานทั้งสองรายการนี้ได้รับการอนุมัติแล้วโดยไม่มีการกำหนด Delivery date ที่แน่นอน.

**Key points:**
- Support team จะจัดทำเอกสาร Escalation process
- Product manager จะทำการนัดหมาย Customer interview
- งานทั้งสองรายการได้รับการอนุมัติแล้ว
- ไม่มีการกำหนด Delivery date ที่แน่นอนสำหรับทั้งสองรายการ

**Extracted tasks:**
- `medium` จัดทำเอกสารกระบวนการส่งต่อปัญหา (Escalation Process) — due: None, page: 1
- `medium` นัดหมายการสัมภาษณ์ลูกค้า — due: None, page: 1

### `05_no_actions.pdf` — PDF ไม่มี Action Items

**Summary:** DocuMind AI เป็นแพลตฟอร์ม document intelligence ระบบทำหน้าที่สรุปไฟล์ PDF และสกัด action items เพื่อนำมาตรวจสอบ นอกจากนี้ระบบยังใช้งาน PostgreSQL, Redis และ object storage อีกด้วย ทั้งนี้ เอกสารฉบับนี้อธิบายเฉพาะ product background เท่านั้น

**Key points:**
- DocuMind AI เป็นแพลตฟอร์ม document intelligence
- ทำหน้าที่สรุปไฟล์ PDF และสกัด action items เพื่อการตรวจสอบ
- ใช้งาน PostgreSQL, Redis และ object storage
- เอกสารนี้อธิบายเฉพาะ product background เท่านั้น

### `06_scanned.pdf` — PDF สแกน (ไม่มี Text Layer)
- Text layer: `NO_TEXT_LAYER`

### `07_long_context.pdf` — PDF ข้อความยาวเกิน context

**Summary:** ทีม data team มีแผนย้าย analytics warehouse ภายในวันที่ 2027-05-31 และส่วนที่เหลือของเอกสารเป็นข้อมูลอ้างอิงและขอบเขตงานที่ทีมตกลงร่วมกัน รุ่นปัจจุบัน (current release) ประกอบด้วย document intake flow, processing queue และ review screen นอกจากนี้ dashboard ของระบบยังแสดงข้อมูล service health, recent documents และ open work items สำหรับแต่ละทีม แพลตฟอร์มมีการเก็บบันทึก audit trail สำหรับ uploads, processing events และ review decisions ในส่วนของ Retention rules ได้ถูกบันทึกไว้ใน operations handbook และได้รับการทบทวนทุกไตรมาส โดยทีมได้หารือเรื่อง capacity planning, support coverage และ training schedule ในระหว่างการประชุม

**Key points:**
- data team มีแผนจะย้าย analytics warehouse ภายในวันที่ 2027-05-31
- current release ประกอบด้วย document intake flow, processing queue และ review screen
- dashboard แสดงข้อมูล service health, recent documents และ open work items สำหรับแต่ละทีม
- แพลตฟอร์มมีการเก็บบันทึก audit trail สำหรับ uploads, processing events และ review decisions
- Retention rules ถูกบันทึกไว้ใน operations handbook และมีการทบทวนทุกไตรมาส
- ทีมได้หารือเรื่อง capacity planning, support coverage และ training schedule โดยไม่มีการเปลี่ยนแปลงการตัดสินใจ

**Extracted tasks:**
- `medium` ย้ายระบบ analytics warehouse — due: 2027-05-31, page: 1

### `08_buddhist_year.pdf` — PDF มีวันที่แบบ พ.ศ.

**Summary:** ที่ประชุมได้อนุมัติแผนงานประจำปีเรียบร้อยแล้ว. ทีมการเงินจะส่งรายงานการเงินภายในวันที่ 15 มีนาคม 2569. นอกจากนี้ legal team จะต้อง renew สัญญา vendor contract ภายในวันที่ 2569-06-30. การประชุมปิดท้ายด้วยการทบทวน annual calendar.

**Key points:**
- ที่ประชุมอนุมัติแผนงานประจำปี
- ทีมการเงินจะส่งรายงานการเงินภายในวันที่ 15 มีนาคม 2569
- legal team ต้อง renew สัญญา vendor contract ภายในวันที่ 2569-06-30
- การประชุมจบลงด้วยการทบทวน annual calendar

**Extracted tasks:**
- `medium` ส่งรายงานการเงิน — due: 2026-03-15, page: 1
- `medium` ต่อสัญญา vendor contract — due: 2026-06-30, page: 1

### `09_relative_date.pdf` — PDF มีวันที่สัมพัทธ์

**Summary:** ฝ่าย Marketing จะทำการสรุปรายละเอียดเกี่ยวกับ launch campaign ให้เสร็จสิ้นก่อนการประชุมวางแผนครั้งถัดไป นอกจากนี้ ทีมงานยังได้ลงความเห็นร่วมกันว่าจะทบทวน roadmap ในสัปดาห์หน้า ทั้งนี้ ในบันทึกการประชุมไม่ได้มีการระบุวันที่ที่แน่นอนไว้

**Key points:**
- ฝ่าย Marketing จะสรุป launch campaign ก่อนการประชุมวางแผนครั้งถัดไป
- ทีมงานตกลงที่จะทบทวน roadmap ในสัปดาห์หน้า
- ไม่มีการระบุวันที่ที่แน่นอนในบันทึกการประชุม

**Extracted tasks:**
- `medium` สรุปแคมเปญการเปิดตัว — due: None, page: 1
- `medium` ทบทวนแผนการดำเนินงาน (Roadmap) — due: None, page: 1

### `10_mixed_language.pdf` — PDF ภาษาไทยผสมอังกฤษ

**Summary:** ทีมวิศวกรรมต้องส่ง weekly progress report ภายในวันที่ 2027-07-15. ทางด้าน Marketing จะเตรียม launch campaign ก่อนสิ้นเดือน. ที่ประชุมได้รับทราบกำหนดการทั้งหมดเรียบร้อยแล้ว. จากนั้นจึงได้ทำการปิดการประชุม.

**Key points:**
- ทีมวิศวกรรมต้องส่ง weekly progress report ภายในวันที่ 2027-07-15
- Marketing จะเตรียม launch campaign ก่อนสิ้นเดือน
- ที่ประชุมรับทราบกำหนดการและปิดการประชุม

**Extracted tasks:**
- `medium` ส่ง weekly progress report ของทีมวิศวกรรม — due: 2027-07-15, page: 1
- `medium` เตรียม launch campaign โดยทีม Marketing — due: None, page: 1

