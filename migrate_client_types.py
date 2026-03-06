"""Fix client_type: map old 'government' and 'business' to 'enterprise' for polymorphic Client."""
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
db_path = BASE_DIR / "isms.db"

if not db_path.exists():
    print("No isms.db found.")
    exit(1)

conn = sqlite3.connect(db_path)
cur = conn.cursor()
cur.execute("UPDATE clients SET client_type = 'enterprise' WHERE client_type IN ('government', 'business')")
n = cur.rowcount
conn.commit()
conn.close()
print(f"Updated {n} client(s) to client_type 'enterprise'. Done.")
