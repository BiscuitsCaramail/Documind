from app.schemas.task import TaskExtractionPayload
from app.services import gemini_service

TASK_PROMPT = """You extract concrete action items from a document. Return only the JSON object.
Rules:
- Extract only actions explicitly requested or agreed in the document. Never invent tasks.
- title: a short Thai action phrase (at most 120 characters).
- description: 1-2 Thai sentences with enough context; keep names and numbers as written.
- priority: "high" for explicit urgency or blocking work, otherwise "medium" or "low".
- due_date: an absolute deadline as Gregorian YYYY-MM-DD only. If there is no absolute
  deadline, due_date must be null.
- Convert Buddhist Era years to Gregorian (2569 -> 2026).
- Never guess a deadline. For relative phrases such as "next week", "end of month", or
  "before the next meeting", set due_date to null and append to description:
  (ระบุในเอกสาร: "<the original phrase>")
- source_page: the [Page N] marker where the action appears, otherwise null.
- Return at most 20 tasks. If there are no action items, return {{"tasks": []}}.

Document text:
---
{text}
---
"""

TASK_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "tasks": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "title": {"type": "STRING"},
                    "description": {"type": "STRING"},
                    "priority": {"type": "STRING", "enum": ["low", "medium", "high"]},
                    "due_date": {"type": "STRING", "nullable": True},
                    "source_page": {"type": "INTEGER", "nullable": True},
                },
                "required": ["title", "priority"],
            },
        }
    },
    "required": ["tasks"],
}


def extract_tasks(text: str) -> TaskExtractionPayload:
    """Ask Gemini for action items and validate them before they are stored."""
    raw_text = gemini_service.request_structured(TASK_PROMPT.format(text=text), TASK_SCHEMA)
    return gemini_service.parse_structured(raw_text, TaskExtractionPayload)
