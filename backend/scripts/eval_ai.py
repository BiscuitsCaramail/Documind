"""Run the DocuMind AI quality evaluation against the real Gemini provider.

Usage (from the backend directory, with GEMINI_API_KEY configured in ../.env):

    .\\.venv\\Scripts\\python.exe scripts/eval_ai.py
    .\\.venv\\Scripts\\python.exe scripts/eval_ai.py --only 01,03,09
    .\\.venv\\Scripts\\python.exe scripts/eval_ai.py --write-doc

The script is intentionally not part of the default pytest run. It writes the
raw results to ``tmp/ai_eval_result.json`` and can refresh ``docs/ai-eval.md``.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import date, datetime
from pathlib import Path
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))

if hasattr(sys.stdout, "reconfigure"):
    # Windows consoles often use cp1252, which cannot print Thai summaries.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from app.core.errors import AppError  # noqa: E402
from app.services import gemini_service, pdf_service, task_extraction  # noqa: E402

FIXTURE_DIR = BACKEND_DIR / "tests" / "fixtures"
PDF_DIR = FIXTURE_DIR / "pdfs"
CASE_FILE = FIXTURE_DIR / "ai_eval.json"
RESULT_FILE = PROJECT_ROOT / "tmp" / "ai_eval_result.json"
DOC_FILE = PROJECT_ROOT / "docs" / "ai-eval.md"

RETRY_DELAYS = (20, 40, 60)
PAUSE_BETWEEN_CALLS = 2.0
MIN_RECALL = 0.80
MAX_FALSE_POSITIVE_RATE = 0.10


def with_retry(call, description: str):
    last_error: Exception | None = None
    for attempt, delay in enumerate((*RETRY_DELAYS, None), start=1):
        try:
            return call()
        except gemini_service.AITransientError as exc:
            last_error = exc
            if delay is None:
                break
            print(f"  transient error on {description} (attempt {attempt}); retrying in {delay}s")
            time.sleep(delay)
    raise last_error  # type: ignore[misc]


def due_date_of(value: str | None) -> date | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00")).date()


def combined_text(task: Any) -> str:
    return f"{task.title} {task.description}".casefold()


def keyword_groups(item: dict) -> list[list[str]]:
    groups = item.get("keywords_any") or [item.get("keywords", [])]
    return [list(group) for group in groups]


def matches_expected(task: Any, item: dict) -> bool:
    haystack = combined_text(task)
    return any(
        group and all(keyword.casefold() in haystack for keyword in group)
        for group in keyword_groups(item)
    )


def match_actions(tasks: list[Any], expected: list[dict]) -> tuple[list[dict], list[Any]]:
    remaining = list(tasks)
    matches: list[dict] = []
    for item in expected:
        found = next((task for task in remaining if matches_expected(task, item)), None)
        matched_by = "keywords"
        if found is None and item.get("due_date"):
            target = date.fromisoformat(item["due_date"])
            found = next((task for task in remaining if task.due_date == target), None)
            matched_by = "due_date"
        if found is not None:
            remaining.remove(found)
            matches.append(
                {
                    "expected": item,
                    "task": found,
                    "matched": True,
                    "matched_by": matched_by,
                }
            )
        else:
            matches.append({"expected": item, "task": None, "matched": False, "matched_by": None})
    return matches, remaining


def evaluate_case(case: dict, pause: float) -> dict[str, Any]:
    path = PDF_DIR / case["file"]
    result: dict[str, Any] = {
        "file": case["file"],
        "label": case["label"],
        "text_layer": case["text_layer"],
        "deadline_free": case["deadline_free"],
        "due_date_check": case.get("due_date_check"),
        "summary": None,
        "summary_error": None,
        "tasks": [],
        "extraction_error": None,
        "matches": [],
        "false_positives": [],
        "deadline_hallucinations": 0,
        "json_valid_calls": 0,
        "attempted_calls": 0,
        "char_count": None,
        "page_count": None,
        "summary_latency_ms": None,
        "extraction_latency_ms": None,
    }

    try:
        extracted = pdf_service.extract_text(path.read_bytes())
    except AppError as exc:
        result["text_layer_error"] = exc.code
        result["text_layer_pass"] = exc.code == "NO_TEXT_LAYER"
        return result

    result["text_layer_pass"] = not case["text_layer"]
    result["char_count"] = extracted.char_count
    result["page_count"] = len(extracted.pages)

    result["attempted_calls"] += 1
    started = time.perf_counter()
    try:
        summary = with_retry(
            lambda: gemini_service.generate_summary(extracted.text),
            f"{case['file']} summary",
        )
        result["summary"] = summary.model_dump()
        result["json_valid_calls"] += 1
    except (gemini_service.AITransientError, gemini_service.AIPermanentError) as exc:
        result["summary_error"] = str(exc)
        summary = None
    result["summary_latency_ms"] = int((time.perf_counter() - started) * 1000)

    time.sleep(pause)

    result["attempted_calls"] += 1
    started = time.perf_counter()
    extraction = None
    try:
        extraction = with_retry(
            lambda: task_extraction.extract_tasks(extracted.text),
            f"{case['file']} extraction",
        )
        result["json_valid_calls"] += 1
    except (gemini_service.AITransientError, gemini_service.AIPermanentError) as exc:
        result["extraction_error"] = str(exc)
    result["extraction_latency_ms"] = int((time.perf_counter() - started) * 1000)

    if extraction is None:
        return result

    tasks = extraction.tasks
    result["tasks"] = [task.model_dump(mode="json") for task in tasks]
    matches, false_positives = match_actions(tasks, case["expected_actions"])
    result["matches"] = [
        {
            "expected": match["expected"],
            "matched": match["matched"],
            "matched_by": match["matched_by"],
            "task": (
                {
                    "title": match["task"].title,
                    "due_date": match["task"].due_date.isoformat()
                    if match["task"].due_date
                    else None,
                }
                if match["task"] is not None
                else None
            ),
        }
        for match in matches
    ]
    result["false_positives"] = [
        {"title": task.title, "due_date": task.due_date.isoformat() if task.due_date else None}
        for task in false_positives
    ]

    if case["deadline_free"]:
        result["deadline_hallucinations"] = sum(1 for task in tasks if task.due_date is not None)

    if case.get("due_date_check") == "buddhist":
        expected_dates = [
            date.fromisoformat(item["due_date"])
            for item in case["expected_actions"]
            if item["due_date"]
        ]
        actual_dates = [
            match["task"].due_date
            for match in matches
            if match["task"] is not None and match["task"].due_date is not None
        ]
        result["buddhist_expected"] = len(expected_dates)
        result["buddhist_correct"] = sum(
            1 for expected_date in expected_dates if expected_date in actual_dates
        )

    return result


def aggregate(results: list[dict]) -> dict[str, Any]:
    expected_total = 0
    matched_total = 0
    extracted_total = 0
    false_positive_total = 0
    deadline_hallucinations = 0
    json_valid = 0
    attempted = 0
    text_layer_expected = 0
    text_layer_passed = 0
    buddhist_expected = 0
    buddhist_correct = 0

    for result in results:
        if not result["text_layer"]:
            text_layer_expected += 1
            text_layer_passed += int(bool(result.get("text_layer_pass")))

        json_valid += result["json_valid_calls"]
        attempted += result["attempted_calls"]

        if not result["text_layer"]:
            continue

        matches = result["matches"]
        expected_total += len(matches)
        matched_total += sum(1 for match in matches if match["matched"])
        extracted_total += len(result["tasks"])
        false_positive_total += len(result["false_positives"])
        deadline_hallucinations += result["deadline_hallucinations"]
        buddhist_expected += result.get("buddhist_expected", 0)
        buddhist_correct += result.get("buddhist_correct", 0)

    return {
        "expected_actions": expected_total,
        "matched_actions": matched_total,
        "recall": matched_total / expected_total if expected_total else 1.0,
        "extracted_actions": extracted_total,
        "false_positives": false_positive_total,
        "false_positive_rate": (false_positive_total / extracted_total if extracted_total else 0.0),
        "deadline_hallucinations": deadline_hallucinations,
        "json_valid_calls": json_valid,
        "attempted_calls": attempted,
        "json_valid_rate": json_valid / attempted if attempted else 1.0,
        "text_layer_expected": text_layer_expected,
        "text_layer_passed": text_layer_passed,
        "buddhist_expected": buddhist_expected,
        "buddhist_correct": buddhist_correct,
        "buddhist_accuracy": (buddhist_correct / buddhist_expected if buddhist_expected else 1.0),
    }


def threshold_failures(metrics: dict) -> list[str]:
    failures: list[str] = []
    if metrics["recall"] < MIN_RECALL:
        failures.append(f"action recall {metrics['recall']:.1%} < {MIN_RECALL:.0%}")
    if metrics["false_positive_rate"] > MAX_FALSE_POSITIVE_RATE:
        failures.append(
            "false positive rate "
            f"{metrics['false_positive_rate']:.1%} > {MAX_FALSE_POSITIVE_RATE:.0%}"
        )
    if metrics["deadline_hallucinations"] != 0:
        failures.append(
            f"deadline hallucinations: {metrics['deadline_hallucinations']} (expected 0)"
        )
    if metrics["buddhist_accuracy"] < 1.0:
        failures.append("Buddhist year conversion is not 100%")
    if metrics["json_valid_rate"] < 1.0:
        failures.append("structured output is not valid JSON in 100% of calls")
    if metrics["text_layer_passed"] != metrics["text_layer_expected"]:
        failures.append("scanned PDF text-layer rejection is not 100%")
    return failures


def render_markdown(results: list[dict], metrics: dict) -> str:
    recall = f"{metrics['recall']:.1%}"
    fp_rate = f"{metrics['false_positive_rate']:.1%}"
    json_rate = f"{metrics['json_valid_rate']:.0%}"
    thai_rate = f"{metrics['buddhist_accuracy']:.0%}"
    lines = [
        "# AI Quality Evaluation",
        "",
        f"- **Run date:** {datetime.now().date().isoformat()}",
        "- **Model:** see `GEMINI_MODEL` in `.env` (currently `gemini-3.5-flash`)",
        "- **Fixtures:** `backend/tests/fixtures/pdfs/` + `backend/tests/fixtures/ai_eval.json`",
        "- **Script:** `backend/scripts/eval_ai.py`",
        "",
        "## Automated metrics",
        "",
        "| Metric | Target | Result |",
        "|---|---|---|",
        f"| Action item recall | ≥ 80% | {recall} |",
        f"| False positive rate | ≤ 10% | {fp_rate} |",
        f"| Deadline hallucinations | 0 | {metrics['deadline_hallucinations']} |",
        f"| Buddhist year conversion | 100% | {thai_rate} |",
        f"| Structured JSON valid | 100% | {json_rate} |",
        (
            "| Scanned PDF rejection | 100% | "
            f"{metrics['text_layer_passed']}/{metrics['text_layer_expected']} |"
        ),
        "",
        "## Per-fixture results",
        "",
        "| Fixture | Expected | Matched | Extracted | False positives |",
        "|---|---|---|---|---|",
    ]
    for result in results:
        if not result["text_layer"]:
            lines.append(f"| `{result['file']}` | — | — | — | — |")
            continue
        matched = sum(1 for match in result["matches"] if match["matched"])
        lines.append(
            f"| `{result['file']}` | {len(result['matches'])} | {matched} | "
            f"{len(result['tasks'])} | {len(result['false_positives'])} |"
        )

    lines.extend(
        [
            "",
            "## Manual summary quality (1–5)",
            "",
            "> ให้คะแนนโดยคนอ่านเทียบกับต้นฉบับ: 5 = ตรงและครบ, 1 = ไม่ตรง/แต่งข้อมูล",
            "",
            "| Fixture | Score | Notes |",
            "|---|---|---|",
        ]
    )
    for result in results:
        if result.get("summary"):
            lines.append(f"| `{result['file']}` | _pending_ | |")
    lines.extend(
        [
            "",
            "## Extracted summaries and tasks",
            "",
        ]
    )
    for result in results:
        lines.append(f"### `{result['file']}` — {result['label']}")
        if result.get("text_layer_error"):
            lines.append(f"- Text layer: `{result['text_layer_error']}`")
        if result.get("summary_error"):
            lines.append(f"- Summary error: `{result['summary_error']}`")
        if result.get("extraction_error"):
            lines.append(f"- Extraction error: `{result['extraction_error']}`")
        if result.get("summary"):
            lines.append("")
            lines.append(f"**Summary:** {result['summary']['summary']}")
            lines.append("")
            lines.append("**Key points:**")
            lines.extend(f"- {point}" for point in result["summary"]["key_points"])
        if result.get("tasks"):
            lines.append("")
            lines.append("**Extracted tasks:**")
            for task in result["tasks"]:
                lines.append(
                    f"- `{task['priority']}` {task['title']} — due: {task['due_date']}, "
                    f"page: {task['source_page']}"
                )
        lines.append("")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--only",
        default="",
        help="Comma-separated fixture prefixes to run, e.g. 01,03,09",
    )
    parser.add_argument("--pause", type=float, default=PAUSE_BETWEEN_CALLS)
    parser.add_argument("--write-doc", action="store_true", help="Refresh docs/ai-eval.md")
    args = parser.parse_args()

    case_data = json.loads(CASE_FILE.read_text(encoding="utf-8"))
    cases = case_data["fixtures"]
    if args.only:
        prefixes = tuple(part.strip() for part in args.only.split(",") if part.strip())
        cases = [case for case in cases if case["file"].startswith(prefixes)]

    print(f"running {len(cases)} fixtures with {len(cases) * 2} AI calls")
    results = []
    for index, case in enumerate(cases, start=1):
        print(f"[{index}/{len(cases)}] {case['file']}")
        result = evaluate_case(case, args.pause)
        results.append(result)
        if result.get("summary"):
            print(f"  summary: {result['summary']['summary'][:90]}...")
        print(
            f"  tasks: {len(result['tasks'])}, matched: "
            f"{sum(1 for match in result['matches'] if match['matched'])}/"
            f"{len(result['matches'])}, false positives: {len(result['false_positives'])}"
        )

    metrics = aggregate(results)
    failures = threshold_failures(metrics)

    RESULT_FILE.parent.mkdir(parents=True, exist_ok=True)
    RESULT_FILE.write_text(
        json.dumps({"metrics": metrics, "results": results}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("\nmetrics")
    for key, value in metrics.items():
        print(f"  {key}: {value}")
    print(f"\nraw results: {RESULT_FILE}")

    if args.write_doc:
        DOC_FILE.parent.mkdir(parents=True, exist_ok=True)
        DOC_FILE.write_text(render_markdown(results, metrics), encoding="utf-8")
        print(f"wrote {DOC_FILE}")

    if failures:
        print("\nthreshold failures:")
        for failure in failures:
            print(f"  - {failure}")
        return 1

    print("\nall quality thresholds passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
