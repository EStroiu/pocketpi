import json
from datetime import datetime
from pathlib import Path

FOLDER = Path(__file__).resolve().parent.parent / "captures"


def save(kind, data, folder=FOLDER):
    folder.mkdir(exist_ok=True)
    now = datetime.now()
    path = folder / f"{kind}-{now:%Y%m%d-%H%M%S}.json"
    path.write_text(json.dumps({"time": now.isoformat(timespec="seconds"), **data}, indent=2))
    return path
