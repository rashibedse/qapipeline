import json
from pathlib import Path

HISTORY_FILE = Path(__file__).parent / "results_history.json"

def load_history():
    if not HISTORY_FILE.exists():
        return []
    with open(HISTORY_FILE, "r") as f:
        return json.load(f)

def save_history(history):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)

def append_failure(record):
    history = load_history()
    history.append(record)
    save_history(history)

def has_failed_before(feature, scenario, step_name):
    history = load_history()
    for record in history:
        if (
            record["feature"] == feature and
            record["scenario"] == scenario and
            record["step_name"] == step_name
        ):
            return True
    return False
