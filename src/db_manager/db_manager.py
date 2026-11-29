import sqlite3
from contextlib import contextmanager
from pathlib import Path


"""
Class that handle the SQLite database and provides connections
"""
class SQLConnectionManager:
    def __init__(self, db_path: str):
        self.db_path = Path(db_path)
        self._create_db()


    def _create_db(self):
        if not self.db_path.exists():
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            self.db_path.touch()


    @contextmanager
    def get_connection(self):
        connection = sqlite3.connect(
            self.db_path,
            timeout=30.0
        )
        try:
            yield connection
            connection.commit()
        except Exception as e:
            connection.rollback()
            raise e
        finally:
            connection.close()