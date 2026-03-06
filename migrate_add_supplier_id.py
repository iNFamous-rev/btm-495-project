"""One-time migration: add equipment.supplier_id and ensure suppliers table exists."""
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
db_path = BASE_DIR / "isms.db"

if not db_path.exists():
    print("No isms.db found. Run the app once, then run seed_db.py.")
    exit(0)

conn = sqlite3.connect(db_path)
cur = conn.cursor()

# Check if equipment has supplier_id
cur.execute("PRAGMA table_info(equipment)")
cols = [row[1] for row in cur.fetchall()]
if "supplier_id" not in cols:
    cur.execute("ALTER TABLE equipment ADD COLUMN supplier_id INTEGER REFERENCES suppliers(id)")
    print("Added column equipment.supplier_id")
else:
    print("Column equipment.supplier_id already exists")

conn.commit()
conn.close()
print("Migration done.")
