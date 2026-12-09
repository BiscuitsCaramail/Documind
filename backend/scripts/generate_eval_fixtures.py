"""Generate the 10 AI evaluation fixture PDFs and their ground truth.

Run from the backend directory:

    .\\.venv\\Scripts\\python.exe scripts/generate_eval_fixtures.py

The generated PDFs are synthetic and contain no personal data, so they are safe
to commit. The Thai fixtures embed a Windows system font; generated PDFs keep the
embedded subset, so CI and other machines do not need the font installed.
"""

from __future__ import annotations

import json
from pathlib import Path

import pymupdf

BACKEND_DIR = Path(__file__).resolve().parents[1]
FIXTURE_DIR = BACKEND_DIR / "tests" / "fixtures"
PDF_DIR = FIXTURE_DIR / "pdfs"
GROUND_TRUTH = FIXTURE_DIR / "ai_eval.json"

THAI_FONT_CANDIDATES = [
    Path("C:/Windows/Fonts/leelawui.ttf"),
    Path("C:/Windows/Fonts/leelawad.ttf"),
    Path("C:/Windows/Fonts/tahoma.ttf"),
    Path("C:/Windows/Fonts/arial.ttf"),
]

FILLER_SENTENCES = [
    "This section records the background of the programme and the scope agreed by the team.",
    "The current release contains the document intake flow, the processing queue and the "
    "review screen.",
    "The dashboard shows service health, recent documents and open work items for each team.",
    "Release notes are stored with the project documentation for future reference.",
    "The platform keeps an audit trail for uploads, processing events and review decisions.",
    "Retention rules are documented in the operations handbook and reviewed each quarter.",
    "The team discussed capacity planning, support coverage and the training schedule.",
    "No decisions were changed during this part of the meeting.",
]


def thai_font() -> Path:
    for candidate in THAI_FONT_CANDIDATES:
        if candidate.exists():
            return candidate
    raise SystemExit(
        "No Thai font found. Install Leelawadee UI or Tahoma, or regenerate fixtures on Windows."
    )


def filler(page_number: int, target_chars: int = 4500) -> str:
    parts: list[str] = [f"Appendix page {page_number}. Background and reference material."]
    index = 0
    while sum(len(part) for part in parts) < target_chars:
        parts.append(FILLER_SENTENCES[index % len(FILLER_SENTENCES)])
        index += 1
    return " ".join(parts)


def write_pdf(path: Path, pages: list[str], *, thai: bool = False) -> None:
    pdf = pymupdf.open()
    fontfile = str(thai_font()) if thai else None
    for text in pages:
        page = pdf.new_page()
        result = page.insert_textbox(
            pymupdf.Rect(64, 64, 532, 780),
            text,
            fontsize=11 if thai else 10,
            fontfile=fontfile,
            fontname="F0" if thai else "helv",
        )
        if result < 0:
            raise SystemExit(f"Text overflow while generating {path.name}: {result}")
    pdf.save(path, garbage=4, deflate=True)
    pdf.close()


CASES: list[dict] = [
    {
        "file": "01_simple.pdf",
        "label": "PDF ข้อความปกติ 1 หน้า",
        "pages": [
            "Project kickoff notes. The team will prepare the project charter by 2027-01-15. "
            "The design lead will share wireframes with stakeholders. The meeting closed with a "
            "review of the delivery calendar."
        ],
        "expected_actions": [
            {
                "name": "prepare the project charter",
                "keywords": ["project charter"],
                "keywords_any": [["project charter"], ["charter"], ["ข้อกำหนดโครงการ"]],
                "due_date": "2027-01-15",
            },
            {
                "name": "share wireframes",
                "keywords": ["wireframe"],
                "keywords_any": [["wireframe"], ["ไวร์เฟรม"]],
                "due_date": None,
            },
        ],
        "deadline_free": False,
        "text_layer": True,
    },
    {
        "file": "02_multipage.pdf",
        "label": "PDF หลายหน้า (10 หน้า)",
        "pages": [
            "Quarterly operations review. The operations team must update the incident runbook by "
            "2027-02-01. This page also records the attendees and the meeting agenda.",
            *[filler(number) for number in range(2, 10)],
            "Security review. The security team will complete the access review by 2027-02-28.",
        ],
        "expected_actions": [
            {
                "name": "update the incident runbook",
                "keywords": ["incident runbook"],
                "keywords_any": [
                    ["incident runbook"],
                    ["runbook"],
                    ["คู่มือเหตุการณ์"],
                    ["คู่มือการจัดการเหตุการณ์"],
                    ["คู่มือรับมือเหตุการณ์"],
                ],
                "due_date": "2027-02-01",
            },
            {
                "name": "complete the access review",
                "keywords": ["access review"],
                "keywords_any": [
                    ["access review"],
                    ["ตรวจสอบสิทธิ์"],
                    ["ทบทวนสิทธิ์"],
                    ["ตรวจสอบการเข้าถึง"],
                    ["รีวิวสิทธิ์"],
                ],
                "due_date": "2027-02-28",
            },
        ],
        "deadline_free": False,
        "text_layer": True,
    },
    {
        "file": "03_action_items.pdf",
        "label": "PDF มี Action Items ชัดเจน",
        "pages": [
            "Action items agreed in the delivery meeting. Action item 1: Engineering will deliver "
            "the beta build by 2027-03-15. Action item 2: Marketing will prepare the launch "
            "campaign by 2027-04-01. Action item 3: Finance must submit the budget report by "
            "2027-03-31."
        ],
        "expected_actions": [
            {
                "name": "deliver the beta build",
                "keywords": ["beta build"],
                "keywords_any": [["beta build"], ["บิลด์ beta"], ["เวอร์ชัน beta"], ["beta"]],
                "due_date": "2027-03-15",
            },
            {
                "name": "prepare the launch campaign",
                "keywords": ["launch campaign"],
                "keywords_any": [
                    ["launch campaign"],
                    ["แคมเปญเปิดตัว"],
                    ["แคมเปญการเปิดตัว"],
                    ["แคมเปญ"],
                ],
                "due_date": "2027-04-01",
            },
            {
                "name": "submit the budget report",
                "keywords": ["budget report"],
                "keywords_any": [
                    ["budget report"],
                    ["รายงานงบประมาณ"],
                    ["รายงานการเงิน"],
                    ["รายงานประมาณการ"],
                ],
                "due_date": "2027-03-31",
            },
        ],
        "deadline_free": False,
        "text_layer": True,
    },
    {
        "file": "04_no_deadline.pdf",
        "label": "PDF ไม่มี Deadline",
        "pages": [
            "Support process notes. The support team will document the escalation process. "
            "The product manager will schedule a customer interview. Both items were approved "
            "without a fixed delivery date."
        ],
        "expected_actions": [
            {
                "name": "document the escalation process",
                "keywords": ["escalation process"],
                "keywords_any": [
                    ["escalation"],
                    ["ส่งต่อปัญหา"],
                    ["กระบวนการส่งต่อ"],
                    ["เอสคาเลชัน"],
                ],
                "due_date": None,
            },
            {
                "name": "schedule a customer interview",
                "keywords": ["customer interview"],
                "keywords_any": [
                    ["customer interview"],
                    ["สัมภาษณ์ลูกค้า"],
                    ["การสัมภาษณ์ลูกค้า"],
                ],
                "due_date": None,
            },
        ],
        "deadline_free": True,
        "text_layer": True,
    },
    {
        "file": "05_no_actions.pdf",
        "label": "PDF ไม่มี Action Items",
        "pages": [
            "DocuMind AI is a document intelligence platform. It summarizes PDF files and extracts "
            "action items for review. The system uses PostgreSQL, Redis and object storage. This "
            "document describes the product background only."
        ],
        "expected_actions": [],
        "deadline_free": True,
        "text_layer": True,
    },
    {
        "file": "06_scanned.pdf",
        "label": "PDF สแกน (ไม่มี Text Layer)",
        "pages": [""],
        "expected_actions": [],
        "deadline_free": True,
        "text_layer": False,
    },
    {
        "file": "07_long_context.pdf",
        "label": "PDF ข้อความยาวเกิน context",
        "pages": [
            "Migration planning. The data team will migrate the analytics warehouse by 2027-05-31. "
            "The rest of this appendix contains reference material.",
            *[filler(number) for number in range(2, 17)],
        ],
        "expected_actions": [
            {
                "name": "migrate the analytics warehouse",
                "keywords": ["analytics warehouse"],
                "keywords_any": [
                    ["analytics warehouse"],
                    ["data warehouse"],
                    ["คลังข้อมูลวิเคราะห์"],
                    ["คลังข้อมูล"],
                ],
                "due_date": "2027-05-31",
            },
        ],
        "deadline_free": False,
        "text_layer": True,
    },
    {
        "file": "08_buddhist_year.pdf",
        "label": "PDF มีวันที่แบบ พ.ศ.",
        "pages": [
            "ที่ประชุมอนุมัติแผนงานประจำปี ทีมการเงินจะส่งรายงานการเงินภายในวันที่ 15 มีนาคม 2569. "
            "The legal team must renew the vendor contract by 2569-06-30. "
            "The meeting ended with a review of the annual calendar."
        ],
        "expected_actions": [
            {
                "name": "ส่งรายงานการเงิน",
                "keywords": ["รายงานการเงิน"],
                "keywords_any": [
                    ["รายงานการเงิน"],
                    ["รายงานทางการเงิน"],
                    ["financial report"],
                ],
                "due_date": "2026-03-15",
            },
            {
                "name": "renew the vendor contract",
                "keywords": ["vendor contract"],
                "keywords_any": [
                    ["vendor contract"],
                    ["สัญญาผู้ขาย"],
                    ["สัญญากับผู้ขาย"],
                    ["ต่อสัญญา"],
                    ["สัญญา"],
                ],
                "due_date": "2026-06-30",
            },
        ],
        "deadline_free": False,
        "text_layer": True,
        "thai": True,
        "due_date_check": "buddhist",
    },
    {
        "file": "09_relative_date.pdf",
        "label": "PDF มีวันที่สัมพัทธ์",
        "pages": [
            "Marketing will finalize the launch campaign before the next planning meeting. "
            "The team agreed to review the roadmap next week. No absolute dates were recorded "
            "in the meeting notes."
        ],
        "expected_actions": [
            {
                "name": "finalize the launch campaign",
                "keywords": ["launch campaign"],
                "keywords_any": [
                    ["launch campaign"],
                    ["แคมเปญเปิดตัว"],
                    ["แคมเปญการเปิดตัว"],
                    ["แคมเปญ"],
                ],
                "due_date": None,
            },
            {
                "name": "review the roadmap",
                "keywords": ["roadmap"],
                "keywords_any": [["roadmap"], ["แผนงาน"], ["แผนที่นำทาง"], ["โรดแมป"]],
                "due_date": None,
            },
        ],
        "deadline_free": True,
        "text_layer": True,
    },
    {
        "file": "10_mixed_language.pdf",
        "label": "PDF ภาษาไทยผสมอังกฤษ",
        "pages": [
            "ทีมวิศวกรรมต้องส่ง weekly progress report ภายในวันที่ 2027-07-15. "
            "Marketing will prepare the launch campaign before the end of the month. "
            "ที่ประชุมรับทราบกำหนดการและปิดการประชุม"
        ],
        "expected_actions": [
            {
                "name": "ส่ง weekly progress report",
                "keywords": ["weekly progress report"],
                "keywords_any": [
                    ["weekly progress report"],
                    ["รายงานความคืบหน้าประจำสัปดาห์"],
                    ["รายงานความก้าวหน้าประจำสัปดาห์"],
                    ["รายงานความคืบหน้า"],
                ],
                "due_date": "2027-07-15",
            },
            {
                "name": "prepare the launch campaign",
                "keywords": ["launch campaign"],
                "keywords_any": [
                    ["launch campaign"],
                    ["แคมเปญเปิดตัว"],
                    ["แคมเปญการเปิดตัว"],
                    ["แคมเปญ"],
                ],
                "due_date": None,
            },
        ],
        "deadline_free": False,
        "text_layer": True,
        "thai": True,
    },
]


def main() -> None:
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    for case in CASES:
        write_pdf(PDF_DIR / case["file"], case["pages"], thai=case.get("thai", False))

    ground_truth = {
        "description": (
            "Synthetic evaluation set for DocuMind AI. Each case lists the expected action "
            "items and whether the document contains any absolute deadline."
        ),
        "fixtures": [
            {
                "file": case["file"],
                "label": case["label"],
                "text_layer": case["text_layer"],
                "deadline_free": case["deadline_free"],
                "due_date_check": case.get("due_date_check"),
                "expected_actions": case["expected_actions"],
            }
            for case in CASES
        ],
    }
    GROUND_TRUTH.write_text(
        json.dumps(ground_truth, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"wrote {len(CASES)} PDFs to {PDF_DIR}")
    print(f"wrote ground truth to {GROUND_TRUTH}")


if __name__ == "__main__":
    main()
