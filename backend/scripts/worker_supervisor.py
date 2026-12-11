"""Keep the DocuMind background stack alive, and respect the AI budget.

The script supervises two child processes:

* ``celery worker`` - the only process that spends AI quota, so it is stopped
  as soon as the daily budget is spent and started again after midnight
  (Asia/Bangkok). Documents that were waiting are re-queued automatically.
* ``celery beat``   - sends the daily notification job; it never calls Gemini,
  so it keeps running while the worker is paused.

Run it in the foreground::

    python scripts/worker_supervisor.py

or let Windows start it at logon::

    powershell -ExecutionPolicy Bypass -File scripts/install_autostart.ps1
"""

from __future__ import annotations

import argparse
import logging
import subprocess
import sys
import time
from datetime import UTC, datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings  # noqa: E402
from app.database import SessionLocal  # noqa: E402
from app.models import Document  # noqa: E402
from app.services import quota_service  # noqa: E402
from app.services.rate_limit import get_redis_client  # noqa: E402
from app.workers.celery_app import celery_app  # noqa: E402
from sqlalchemy import select, text  # noqa: E402

LOG_DIR = BACKEND_DIR / "logs"
ROOT_DIR = BACKEND_DIR.parent
POLL_SECONDS = 20
STOP_TIMEOUT_SECONDS = 20
DOCKER_RETRY_SECONDS = 300
COMPOSE_RETRY_SECONDS = 60
CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
CELERY_APP = "app.workers.celery_app.celery_app"
DOCKER_DESKTOP_CANDIDATES = [
    Path("C:/Program Files/Docker/Docker/Docker Desktop.exe"),
    Path.home() / "AppData/Local/Programs/DockerDesktop/Docker Desktop.exe",
]


def _setup_logging() -> logging.Logger:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(
        LOG_DIR / "supervisor.log",
        maxBytes=2_000_000,
        backupCount=3,
        encoding="utf-8",
    )
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))

    logger = logging.getLogger("supervisor")
    logger.setLevel(logging.INFO)
    logger.handlers = [handler]
    # pythonw.exe has no console streams; only log to the console when present.
    if sys.stdout is not None:
        console = logging.StreamHandler(sys.stdout)
        console.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        logger.handlers.append(console)
    logger.propagate = False
    return logger


LOG = _setup_logging()


class Child:
    """One supervised process writing to its own log file."""

    def __init__(self, name: str, command: list[str]) -> None:
        self.name = name
        self.command = command
        self.process: subprocess.Popen | None = None
        self._log_file = None

    def is_running(self) -> bool:
        return self.process is not None and self.process.poll() is None

    def start(self) -> None:
        if self.is_running():
            return
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        self._log_file = open(  # noqa: SIM115 - kept open while the child runs
            LOG_DIR / f"{self.name}.log", "a", encoding="utf-8"
        )
        self.process = subprocess.Popen(
            self.command,
            cwd=str(BACKEND_DIR),
            stdout=self._log_file,
            stderr=subprocess.STDOUT,
            creationflags=CREATE_NO_WINDOW,
        )
        LOG.info("%s started (pid %s)", self.name, self.process.pid)

    def stop(self) -> None:
        if not self.is_running():
            self.process = None
            return
        assert self.process is not None
        LOG.info("%s stopping (pid %s)", self.name, self.process.pid)
        self.process.terminate()
        try:
            self.process.wait(timeout=STOP_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            LOG.warning("%s did not stop in %ss, killing it", self.name, STOP_TIMEOUT_SECONDS)
            self.process.kill()
            self.process.wait(timeout=STOP_TIMEOUT_SECONDS)
        LOG.info("%s stopped", self.name)
        self.process = None
        if self._log_file is not None:
            self._log_file.close()
            self._log_file = None


def _celery_command(*arguments: str) -> list[str]:
    return [sys.executable, "-m", "celery", "-A", CELERY_APP, *arguments]


def _infrastructure_ready() -> bool:
    """Postgres and Redis are the two services Celery cannot start without."""
    try:
        get_redis_client().ping()
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
    except Exception:  # pragma: no cover - depends on live services
        return False
    return True


def _docker_desktop_path() -> Path | None:
    for candidate in DOCKER_DESKTOP_CANDIDATES:
        if candidate.is_file():
            return candidate
    return None


def _docker_ready() -> bool:
    try:
        return (
            subprocess.run(
                ["docker", "info"],
                capture_output=True,
                timeout=20,
                creationflags=CREATE_NO_WINDOW,
            ).returncode
            == 0
        )
    except (OSError, subprocess.SubprocessError):
        return False


def _ensure_compose_services() -> None:
    """Start the dev containers even after the user explicitly stopped them."""
    try:
        result = subprocess.run(
            ["docker", "compose", "up", "-d", "postgres", "redis", "s3mock"],
            cwd=str(ROOT_DIR),
            capture_output=True,
            text=True,
            timeout=180,
            creationflags=CREATE_NO_WINDOW,
        )
    except (OSError, subprocess.SubprocessError):
        LOG.exception("docker compose up failed")
        return
    if result.returncode == 0:
        LOG.info("infrastructure containers are up")
    else:
        LOG.warning(
            "docker compose up failed: %s",
            (result.stderr or result.stdout).strip()[:300],
        )


def _release_stuck_documents() -> int:
    """Put documents interrupted by a forced stop back into the queue."""
    with SessionLocal() as db:
        documents = list(db.scalars(select(Document).where(Document.status == "processing")).all())
        now = datetime.now(UTC)
        for document in documents:
            document.status = "queued"
            document.processing_started_at = None
            document.updated_at = now
        db.commit()
    return len(documents)


def _requeue_waiting_documents() -> int:
    """Re-enqueue everything still queued after a pause, with a fresh deadline."""
    with SessionLocal() as db:
        documents = list(db.scalars(select(Document).where(Document.status == "queued")).all())
        now = datetime.now(UTC)
        for document in documents:
            document.updated_at = now
        db.commit()
        document_ids = [str(document.id) for document in documents]

    for document_id in document_ids:
        celery_app.send_task("documents.process", args=[document_id])
    return len(document_ids)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-beat", action="store_true", help="do not supervise celery beat")
    args = parser.parse_args()

    worker = Child(
        "worker",
        _celery_command(
            "worker",
            "--loglevel=info",
            "--concurrency=1",
            "--pool=solo",
            "--hostname=worker@documind",
        ),
    )
    beat = Child(
        "beat",
        _celery_command(
            "beat",
            "--loglevel=info",
            "--schedule",
            str(LOG_DIR / "celerybeat-schedule"),
        ),
    )

    LOG.info(
        "supervisor starting (generation limit %s/day, embedding limit %s/day)",
        settings.AI_DAILY_GENERATION_LIMIT,
        settings.AI_DAILY_EMBEDDING_LIMIT,
    )

    try:
        waiting_logged = False
        last_docker_attempt = 0.0
        last_compose_attempt = 0.0
        while True:
            # At logon Docker Desktop may still be starting, so wait for
            # Postgres/Redis instead of letting the worker crash-loop.
            if not _infrastructure_ready():
                if not waiting_logged:
                    LOG.warning("Postgres/Redis are not ready yet - waiting")
                    waiting_logged = True
                now = time.monotonic()
                docker_up = _docker_ready()
                if not docker_up and now - last_docker_attempt >= DOCKER_RETRY_SECONDS:
                    last_docker_attempt = now
                    docker = _docker_desktop_path()
                    if docker is not None:
                        LOG.info("starting Docker Desktop")
                        subprocess.Popen([str(docker)], creationflags=CREATE_NO_WINDOW)
                    else:  # pragma: no cover - path depends on the machine
                        LOG.warning("Docker Desktop not found; start Postgres/Redis manually")
                if docker_up and now - last_compose_attempt >= COMPOSE_RETRY_SECONDS:
                    last_compose_attempt = now
                    _ensure_compose_services()
                time.sleep(POLL_SECONDS)
                continue

            if waiting_logged:
                LOG.info("Postgres and Redis are ready")
                waiting_logged = False

            try:
                state = quota_service.status()
                paused = bool(state["paused"])
            except Exception:  # pragma: no cover - depends on live Redis
                LOG.exception("cannot read the AI quota state; retrying")
                time.sleep(POLL_SECONDS)
                continue

            if paused:
                if worker.is_running():
                    LOG.warning(
                        "AI quota paused (%s) - stopping the worker",
                        state["paused_reason"],
                    )
                    worker.stop()
                    released = _release_stuck_documents()
                    if released:
                        LOG.warning("returned %s interrupted document(s) to the queue", released)
            else:
                marker = quota_service.paused_day()
                if marker:
                    requeued = _requeue_waiting_documents()
                    quota_service.clear_pause()
                    LOG.info(
                        "quota reset (paused on %s) - %s document(s) re-queued",
                        marker,
                        requeued,
                    )
                if not worker.is_running():
                    worker.start()

            if not args.no_beat and not beat.is_running():
                beat.start()

            time.sleep(POLL_SECONDS)
    except KeyboardInterrupt:
        LOG.info("supervisor interrupted, shutting down children")
    finally:
        worker.stop()
        beat.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
