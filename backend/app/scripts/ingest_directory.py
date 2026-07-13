import argparse
from pathlib import Path

from app.api.dependencies import get_ingestion_service
from app.core.exceptions import DuplicateDocumentError


def ingest_directory(path: Path, service: object) -> dict[str, int]:
    if not path.is_dir():
        raise ValueError(f"Not a directory: {path}")
    files = sorted(path.rglob("*.pdf"))
    summary = {"discovered": len(files), "ingested": 0, "skipped": 0, "failed": 0}
    for pdf in files:
        try:
            service.ingest(pdf.read_bytes(), pdf.name)  # type: ignore[attr-defined]
            summary["ingested"] += 1
        except DuplicateDocumentError:
            summary["skipped"] += 1
        except Exception:
            summary["failed"] += 1
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--path", type=Path, required=True)
    args = parser.parse_args()
    try:
        summary = ingest_directory(args.path, get_ingestion_service())
    except ValueError as exc:
        parser.error(str(exc))
    print(" ".join(f"{key}={value}" for key, value in summary.items()))


if __name__ == "__main__":
    main()
