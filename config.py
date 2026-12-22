"""Environment-backed configuration for DATASLEUTH AI."""
from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv()

DB_PATH = Path(os.getenv("DATASLEUTH_DB_PATH", "datasleuth.db"))
DATA_DIR = Path(os.getenv("DATASLEUTH_DATA_DIR", "data/demo"))
VOLUME_DROP_THRESHOLD = float(os.getenv("DATASLEUTH_VOLUME_DROP_THRESHOLD", "0.25"))
MISSING_THRESHOLD = float(os.getenv("DATASLEUTH_MISSING_THRESHOLD", "0.05"))
LOG_LEVEL = os.getenv("DATASLEUTH_LOG_LEVEL", "INFO")
