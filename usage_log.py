import json
import threading
from datetime import datetime, timezone
from pathlib import Path

from config import LOG_DIR

_lock = threading.Lock()


def write(name, record):
    record = {"time": datetime.now(timezone.utc).isoformat(timespec="seconds"), **record}
    with _lock:
        Path(LOG_DIR).mkdir(parents=True, exist_ok=True)
        with open(Path(LOG_DIR) / name, "a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")


def read(name):
    path = Path(LOG_DIR) / name
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
