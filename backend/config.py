import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR.parent / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")

DATABASE_URL = f"sqlite:///{DATA_DIR / 'realestate.db'}"

APP_TITLE = "Real Estate AI Broker"
APP_VERSION = "1.0.0"
APP_DESCRIPTION = "Agentic AI-powered real estate broker backend"

CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
]
