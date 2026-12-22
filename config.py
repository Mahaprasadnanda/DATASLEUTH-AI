"""Environment-backed configuration for local and serverless deployments."""
from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv()

IS_VERCEL = os.getenv("VERCEL", "").lower() == "1"
DEFAULT_DB_PATH = "/tmp/datasleuth.db" if IS_VERCEL else "datasleuth.db"
DEFAULT_DATA_DIR = "/tmp/datasleuth-demo" if IS_VERCEL else "data/demo"

DB_PATH = Path(os.getenv("DATASLEUTH_DB_PATH", DEFAULT_DB_PATH))
DATA_DIR = Path(os.getenv("DATASLEUTH_DATA_DIR", DEFAULT_DATA_DIR))
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
VOLUME_DROP_THRESHOLD = float(os.getenv("DATASLEUTH_VOLUME_DROP_THRESHOLD", "0.25"))
MISSING_THRESHOLD = float(os.getenv("DATASLEUTH_MISSING_THRESHOLD", "0.05"))
LOG_LEVEL = os.getenv("DATASLEUTH_LOG_LEVEL", "INFO")
