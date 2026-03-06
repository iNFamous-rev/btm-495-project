"""Application configuration for ABONNET ISMS."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY") or "abonnet-isms-dev-secret-key-change-in-production"
    _database_url = os.environ.get("DATABASE_URL") or f"sqlite:///{BASE_DIR / 'isms.db'}"
    # SQLAlchemy expects postgresql:// (some hosts provide postgres://)
    if _database_url.startswith("postgres://"):
        _database_url = _database_url.replace("postgres://", "postgresql://", 1)
    SQLALCHEMY_DATABASE_URI = _database_url
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # Quebec/Montreal tax rates (as decimals)
    GST_RATE = 0.05
    QST_RATE = 0.09975
