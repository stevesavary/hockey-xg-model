import sqlite3
from contextlib import contextmanager
from pathlib import Path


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
            check_same_thread=False, # Permet aux différents threads de Streamlit de partager la ressource
            timeout=30.0 # Évite les crashs "database is locked" en attendant la fin des écritures concurrentes
        )
        try:
            yield connection
            connection.commit()
        except Exception as e:
            connection.rollback()
            raise e
        finally:
            connection.close()