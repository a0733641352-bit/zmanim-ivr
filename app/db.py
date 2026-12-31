import sqlite3
from pathlib import Path
from .config import settings


def connect():
    Path(settings.database_path).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(settings.database_path)
    db.row_factory = sqlite3.Row
    return db


def init_db():
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS callers (
            phone TEXT PRIMARY KEY,
            settlement_code TEXT,
            settlement_name TEXT,
            calculation_method TEXT NOT NULL DEFAULT 'gra',
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS settlements (
            code TEXT PRIMARY KEY,
            name_he TEXT NOT NULL,
            name_en TEXT,
            district TEXT,
            subdistrict TEXT,
            regional_council TEXT,
            latitude REAL,
            longitude REAL,
            timezone TEXT NOT NULL DEFAULT 'Asia/Jerusalem',
            coordinates_verified INTEGER NOT NULL DEFAULT 0
        );
        CREATE INDEX IF NOT EXISTS idx_settlements_name ON settlements(name_he);
        """)


def get_caller(phone: str):
    with connect() as db:
        row = db.execute("SELECT * FROM callers WHERE phone=?", (phone,)).fetchone()
        return dict(row) if row else None


def save_caller(phone: str, **fields):
    current = get_caller(phone) or {"phone": phone}
    current.update(fields)
    with connect() as db:
        db.execute("""INSERT INTO callers(phone, settlement_code, settlement_name, calculation_method)
        VALUES(?,?,?,?) ON CONFLICT(phone) DO UPDATE SET
        settlement_code=excluded.settlement_code,
        settlement_name=excluded.settlement_name,
        calculation_method=excluded.calculation_method,
        updated_at=CURRENT_TIMESTAMP""",
        (phone, current.get("settlement_code"), current.get("settlement_name"), current.get("calculation_method", "gra")))


def search_settlements(q: str, limit: int = 20):
    with connect() as db:
        rows = db.execute("""SELECT code,name_he,district,subdistrict,regional_council,latitude,longitude
        FROM settlements WHERE name_he LIKE ? ORDER BY name_he LIMIT ?""", (f"%{q}%", limit)).fetchall()
        return [dict(r) for r in rows]
