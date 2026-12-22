"""Environment-backed configuration for local, Docker and serverless deployments."""
from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv()

IS_VERCEL = os.getenv("VERCEL", "").lower() == "1"
DEFAULT_DB_PATH = "/tmp/datasleuth.db" if IS_VERCEL else "datasleuth.db"
DEFAULT_DATA_DIR = "/tmp/datasleuth-demo" if IS_VERCEL else "data/demo"
DEFAULT_QDRANT_PATH = "/tmp/datasleuth-qdrant" if IS_VERCEL else ".qdrant"

DB_PATH = Path(os.getenv("DATASLEUTH_DB_PATH", DEFAULT_DB_PATH))
DATA_DIR = Path(os.getenv("DATASLEUTH_DATA_DIR", DEFAULT_DATA_DIR))
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
QDRANT_URL = os.getenv("QDRANT_URL", "").strip()
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY", "").strip()
QDRANT_PATH = Path(os.getenv("QDRANT_PATH", DEFAULT_QDRANT_PATH))
DEFAULT_QDRANT_ENABLED = "false" if IS_VERCEL and not QDRANT_URL else "true"
QDRANT_ENABLED = os.getenv("DATASLEUTH_QDRANT_ENABLED", DEFAULT_QDRANT_ENABLED).strip().lower() in {"1", "true", "yes"}
QDRANT_COLLECTION = os.getenv("QDRANT_COLLECTION", "datasleuth_incident_memory")
VOLUME_DROP_THRESHOLD = float(os.getenv("DATASLEUTH_VOLUME_DROP_THRESHOLD", "0.25"))
MISSING_THRESHOLD = float(os.getenv("DATASLEUTH_MISSING_THRESHOLD", "0.05"))
LOG_LEVEL = os.getenv("DATASLEUTH_LOG_LEVEL", "INFO")
