"""CLI wrapper for DB bytea -> data/uploads/ image migration.

Runs automatically on API startup when AUTO_MIGRATE=true (with clear_db=False).
Use this CLI only for --dry-run previews or --clear-db cleanup.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings  # noqa: E402
from app.core.database import SessionLocal  # noqa: E402
from app.core.migrations import migrate_db_images_to_disk  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Migrate DB bytea images to data/uploads/")
    parser.add_argument("--dry-run", action="store_true", help="Preview without writing/modifying")
    parser.add_argument("--optimize", action="store_true", help="Optimize images via Pillow")
    parser.add_argument(
        "--clear-db",
        action="store_true",
        help="Null out DB *_content columns after verifying files exist on disk",
    )
    args = parser.parse_args()

    print(f"Target uploads dir: {get_settings().uploads_dir.resolve()}")
    with SessionLocal() as db:
        summary = migrate_db_images_to_disk(
            db,
            dry_run=args.dry_run,
            optimize=args.optimize,
            clear_db=args.clear_db,
        )
    for subdir, stats in summary.items():
        print(f"Summary [{subdir}]: {stats}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
