import logging
import multiprocessing
import time
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from app.api.dependencies import get_evaluation_service
from app.core.config import get_settings
from app.core.logging import configure_logging

logger = logging.getLogger(__name__)


def process_claimed_run(run: dict[str, Any]) -> None:
    """Process one run in isolation so cancellation can terminate provider calls."""
    settings = get_settings()
    configure_logging(settings.log_level)
    get_evaluation_service().process_run(run)


def terminate_run_process(process: multiprocessing.Process, run_id: UUID) -> None:
    logger.info("Terminating cancelled evaluation process", extra={"evaluation_run_id": str(run_id)})
    process.terminate()
    process.join(timeout=5)
    if process.is_alive():
        logger.warning("Force-killing evaluation process", extra={"evaluation_run_id": str(run_id)})
        process.kill()
        process.join(timeout=5)


def main() -> None:
    settings = get_settings()
    configure_logging(settings.log_level)
    service = get_evaluation_service()
    repository = service.repository
    process_context = multiprocessing.get_context("spawn")
    logger.info("Evaluation worker started")
    while True:
        try:
            run = repository.claim_next_pending()
            if run is None:
                time.sleep(settings.evaluation_worker_poll_seconds)
                continue
            run_id = UUID(str(run["id"]))
            process = process_context.Process(
                target=process_claimed_run,
                args=(run,),
                daemon=True,
                name=f"evaluation-{run_id}",
            )
            process.start()
            while process.is_alive():
                process.join(timeout=settings.evaluation_cancel_poll_seconds)
                status = repository.get_run_status(run_id) if process.is_alive() else None
                if process.is_alive() and status in (None, "cancelled"):
                    terminate_run_process(process, run_id)
                    break
            if process.exitcode not in (0, None) and repository.is_run_active(run_id):
                logger.error(
                    "Evaluation child process exited unexpectedly",
                    extra={"evaluation_run_id": str(run_id), "exit_code": process.exitcode},
                )
                repository.update_run(
                    run_id,
                    status="failed",
                    error_message="Evaluation worker process exited unexpectedly.",
                    completed_at=datetime.now(UTC).isoformat(),
                )
        except KeyboardInterrupt:
            return
        except Exception:
            logger.exception("Evaluation worker iteration failed")
            time.sleep(settings.evaluation_worker_poll_seconds)


if __name__ == "__main__":
    main()
