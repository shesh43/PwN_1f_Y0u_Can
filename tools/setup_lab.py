"""Prepare a local MEDIVULN-X environment without overwriting existing data."""

import argparse
from contextlib import closing
import os
import shlex
import socket
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
DATABASE = BACKEND / "medivulnx.db"
BACKUP_DIR = BACKEND / "backups"
ENVIRONMENT = ROOT / ".venv"
REQUIREMENTS = BACKEND / "requirements.txt"
SEED_SCRIPT = BACKEND / "seed.py"


def backup_database(database_path: Path, backup_dir: Path) -> Path:
    backup_dir.mkdir(parents=True, exist_ok=True)
    file_descriptor, backup_name = tempfile.mkstemp(
        prefix="medivulnx-backup-", suffix=".db", dir=backup_dir
    )
    os.close(file_descriptor)
    backup_path = Path(backup_name)

    try:
        with closing(sqlite3.connect(database_path)) as source:
            with closing(sqlite3.connect(backup_path)) as destination:
                source.backup(destination)
                result = destination.execute("PRAGMA integrity_check").fetchone()
                if result is None or result[0] != "ok":
                    raise RuntimeError(
                        f"Database backup failed its integrity check: {result}"
                    )
    except (sqlite3.Error, RuntimeError):
        backup_path.unlink(missing_ok=True)
        raise

    return backup_path


def reset_database(database_path: Path, backup_dir: Path) -> Path:
    backup_path = backup_database(database_path, backup_dir)
    try:
        database_path.unlink()
        for suffix in ("-wal", "-shm"):
            Path(f"{database_path}{suffix}").unlink(missing_ok=True)
    except OSError as exc:
        raise RuntimeError(
            f"Verified backup is available at {backup_path}, but database "
            f"reset did not complete: {exc}"
        ) from exc
    return backup_path


def ensure_api_stopped() -> None:
    try:
        connection = socket.create_connection(("127.0.0.1", 8000), timeout=0.5)
    except ConnectionRefusedError:
        return
    except OSError as exc:
        raise RuntimeError(
            "Could not confirm whether the API is stopped on 127.0.0.1:8000. "
            "Stop it manually before resetting the database."
        ) from exc
    else:
        connection.close()
        raise RuntimeError(
            "An API is responding on 127.0.0.1:8000. Stop it before resetting "
            "the database."
        )


def run(command: list[str], cwd: Path = ROOT) -> None:
    print("+", shlex.join(command))
    subprocess.run(command, cwd=cwd, check=True)


def prepare_environment() -> Path:
    if sys.version_info < (3, 10):
        raise RuntimeError("Python 3.10 or later is required.")

    environment_python = ENVIRONMENT / (
        "Scripts/python.exe" if os.name == "nt" else "bin/python"
    )
    if not environment_python.exists():
        run([sys.executable, "-m", "venv", str(ENVIRONMENT)])

    run(
        [
            str(environment_python),
            "-c",
            "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)",
        ]
    )
    run(
        [
            str(environment_python),
            "-m",
            "pip",
            "install",
            "-r",
            str(REQUIREMENTS),
        ]
    )
    return environment_python


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Install MEDIVULN-X dependencies and seed a local database."
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="back up and replace the existing local database before seeding",
    )
    args = parser.parse_args()

    environment_python = prepare_environment()

    if args.clean and DATABASE.exists():
        ensure_api_stopped()
        backup_path = reset_database(DATABASE, BACKUP_DIR)
        print(f"Existing database backed up to: {backup_path}")

    if DATABASE.exists():
        print(f"Existing database preserved: {DATABASE}")
        print("Use --clean to back it up and recreate the seeded database.")
    else:
        run([str(environment_python), str(SEED_SCRIPT)], cwd=BACKEND)

    print("Setup complete. Start the API and frontend using the README steps.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
