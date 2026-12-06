"""Las descripciones de una frase de cada archivo, guardadas en SQLite con la huella (hash) del archivo."""
import sqlite3
from contextlib import closing
from pathlib import Path


class DescriptionCache:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        db_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(db_path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS descriptions ("
                       "root TEXT, path TEXT, hash TEXT, text TEXT, PRIMARY KEY (root, path))")

    def get(self, root: str, path: str, digest: str) -> str | None:
        """La descripción guardada, solo si el archivo no ha cambiado desde entonces (misma huella)."""
        with closing(sqlite3.connect(self.db_path)) as db:
            row = db.execute("SELECT text FROM descriptions WHERE root = ? AND path = ? AND hash = ?",
                             (root, path, digest)).fetchone()
        return row[0] if row else None

    def put(self, root: str, path: str, digest: str, text: str) -> None:
        with closing(sqlite3.connect(self.db_path)) as db, db:
            db.execute("INSERT OR REPLACE INTO descriptions VALUES (?, ?, ?, ?)", (root, path, digest, text))
