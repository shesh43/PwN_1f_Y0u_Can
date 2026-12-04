from contextlib import closing
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPOSITORY_ROOT))

from tools.setup_lab import ensure_api_stopped, reset_database


class ApiSafetyTests(unittest.TestCase):
    @patch("tools.setup_lab.socket.create_connection")
    def test_refuses_clean_start_when_api_port_is_responding(self, create_connection):
        connection = create_connection.return_value

        with self.assertRaisesRegex(RuntimeError, "Stop it before resetting"):
            ensure_api_stopped()

        connection.close.assert_called_once_with()

    @patch(
        "tools.setup_lab.socket.create_connection",
        side_effect=ConnectionRefusedError,
    )
    def test_allows_clean_start_when_api_port_is_closed(self, create_connection):
        ensure_api_stopped()
        create_connection.assert_called_once_with(("127.0.0.1", 8000), timeout=0.5)


class ResetDatabaseTests(unittest.TestCase):
    def test_reset_backs_up_database_before_removing_database_and_sidecars(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            database = root / "medivulnx.db"
            backup_directory = root / "backups"
            with closing(sqlite3.connect(database)) as connection:
                connection.execute("CREATE TABLE sample (value TEXT)")
                connection.execute("INSERT INTO sample VALUES ('synthetic')")
                connection.commit()
            Path(f"{database}-wal").touch()
            Path(f"{database}-shm").touch()

            backup = reset_database(database, backup_directory)

            self.assertFalse(database.exists())
            self.assertFalse(Path(f"{database}-wal").exists())
            self.assertFalse(Path(f"{database}-shm").exists())
            with closing(sqlite3.connect(backup)) as connection:
                self.assertEqual(
                    connection.execute("SELECT value FROM sample").fetchone(),
                    ("synthetic",),
                )
                self.assertEqual(
                    connection.execute("PRAGMA integrity_check").fetchone(),
                    ("ok",),
                )

    def test_invalid_database_is_not_removed_if_backup_fails(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            database = root / "medivulnx.db"
            backup_directory = root / "backups"
            database.write_text("not a SQLite database", encoding="utf-8")

            with self.assertRaises(sqlite3.DatabaseError):
                reset_database(database, backup_directory)

            self.assertTrue(database.exists())
            self.assertEqual(list(backup_directory.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
