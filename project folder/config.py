import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "development-only-secret")
    DATABASE = BASE_DIR / "instance" / "network_monitor.db"
    HOST = os.getenv("FLASK_HOST", "127.0.0.1")
    PORT = int(os.getenv("FLASK_PORT", "5000"))
    DEBUG = os.getenv("FLASK_DEBUG", "1") == "1"
    MONGO_URI = os.getenv("MONGO_URI", "mongodb://127.0.0.1:27017")
    MONGO_DATABASE = os.getenv("MONGO_DATABASE", "network_observability")
    PACKET_LOSS_WARNING_PERCENT = float(
        os.getenv("PACKET_LOSS_WARNING_PERCENT", "1")
    )
    PACKET_LOSS_CRITICAL_PERCENT = float(
        os.getenv("PACKET_LOSS_CRITICAL_PERCENT", "3")
    )
