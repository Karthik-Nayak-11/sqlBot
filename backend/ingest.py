"""
Ingest Excel files into an SQLite data store.
Reads all .xlsx files from the excel directory and saves them as tables in SQLite.
"""

import os
import json
import pandas as pd
from sqlalchemy import create_engine
from config import settings


def sanitize_column_name(name: str) -> str:
    """Convert column names to clean lowercase with underscores."""
    if not name:
        return "unnamed"
    return (
        str(name)
        .strip()
        .lower()
        .replace(" ", "_")
        .replace("(", "")
        .replace(")", "")
        .replace("/", "_")
        .replace("-", "_")
        .replace(".", "_")
    )


def sanitize_table_name(filename: str) -> str:
    """Convert filename to a clean table name."""
    name = os.path.splitext(filename)[0]
    return (
        name.strip()
        .lower()
        .replace(" ", "_")
        .replace("(", "")
        .replace(")", "")
        .replace("-", "_")
        .replace(".", "_")
    )


def ingest_all():
    """Read all Excel files and save to SQLite in the data directory."""
    excel_dir = settings.excel_dir
    data_dir = settings.data_dir

    os.makedirs(data_dir, exist_ok=True)
    db_path = os.path.join(data_dir, "sqlbot.db")
    engine = create_engine(f"sqlite:///{db_path}")

    manifest = {}  # table_name -> {file, columns, row_count, sample}

    for filename in sorted(os.listdir(excel_dir)):
        if not filename.endswith(".xlsx"):
            continue

        filepath = os.path.join(excel_dir, filename)
        table_name = sanitize_table_name(filename)

        print(f"  Ingesting {filename} → {table_name}...")

        try:
            df = pd.read_excel(filepath, engine="openpyxl")

            # Sanitize column names
            df.columns = [sanitize_column_name(c) for c in df.columns]

            # Handle duplicate column names
            seen = {}
            new_cols = []
            for col in df.columns:
                if col in seen:
                    seen[col] += 1
                    new_cols.append(f"{col}_{seen[col]}")
                else:
                    seen[col] = 0
                    new_cols.append(col)
            df.columns = new_cols

            # Save data to SQLite
            df.to_sql(table_name, engine, if_exists="replace", index=False)

            # Build column info
            columns = []
            for col in df.columns:
                dtype = str(df[col].dtype)
                sample_values = df[col].dropna().head(3).tolist()
                columns.append({
                    "name": col,
                    "type": dtype,
                    "sample_values": [str(v) for v in sample_values],
                    "null_count": int(df[col].isna().sum()),
                })

            manifest[table_name] = {
                "source_file": filename,
                "row_count": len(df),
                "columns": columns,
            }

            print(f"    ✓ {len(df)} rows, {len(df.columns)} columns")

        except Exception as e:
            print(f"    ✗ Error: {e}")

    # Save manifest for introspection fallback
    manifest_path = os.path.join(data_dir, "_manifest.json")
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)

    print(f"\n✓ Ingested {len(manifest)} tables to SQLite at {db_path}")
    return manifest


if __name__ == "__main__":
    print("Starting Excel → SQLite ingestion...")
    ingest_all()
