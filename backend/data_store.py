"""
SQLite-based data store.
Executes raw SQL queries against the local SQLite database.
"""

import os
import json
from typing import Optional
from sqlalchemy import create_engine, text, inspect
from sqlalchemy.engine import Engine
from config import settings


class DataStore:
    """Persistent data store backed by SQLite."""

    def __init__(self):
        self.engine: Optional[Engine] = None
        self.manifest: dict = {}
        self._loaded = False
        self._tables = []

    def load(self):
        """Connect to SQLite and load schema metadata."""
        data_dir = settings.data_dir
        db_path = os.path.join(data_dir, "sqlbot.db")
        
        if not os.path.exists(db_path):
            print("⚠ Database not found. Run 'python ingest.py' first.")
            return

        self.engine = create_engine(f"sqlite:///{db_path}")

        # Introspect tables
        inspector = inspect(self.engine)
        self._tables = inspector.get_table_names()

        # Load manifest if available
        manifest_path = os.path.join(data_dir, "_manifest.json")
        if os.path.exists(manifest_path):
            with open(manifest_path) as f:
                self.manifest = json.load(f)

        self._loaded = True
        print(f"✓ Connected to SQLite. Found {len(self._tables)} tables.")

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    @property
    def table_names(self) -> list[str]:
        return self._tables

    def execute_sql(self, query: str) -> dict:
        """
        Execute a raw SQL query against SQLite securely.
        Returns {columns, rows, returned_count, error_message}.
        """
        if not self.engine:
            return {"error": "Database not loaded"}

        try:
            with self.engine.connect() as conn:
                result = conn.execute(text(query))
                
                # Some queries (like DDL, which should be blocked anyway) won't have columns
                if not result.returns_rows:
                    return {"columns": [], "rows": [], "returned_count": 0}

                columns = list(result.keys())
                # Result rows are tuples, convert to dicts
                rows = [dict(zip(columns, tuple(row))) for row in result.fetchall()]

                return {
                    "columns": columns,
                    "rows": rows,
                    "total_count": len(rows),
                    "returned_count": len(rows),
                }
        except Exception as e:
            return {"error": str(e)}

# Singleton
data_store = DataStore()

