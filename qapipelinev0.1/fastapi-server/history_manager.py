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
    """Legacy: appends individual failure record (flat format)."""
    history = load_history()
    history.append(record)
    save_history(history)

def append_run(run_entry):
    """Append a run entry with nested summary + failures.

    run_entry shape:
    {
        "run_id": "uuid",
        "timestamp": "iso",
        "summary": { "total_tests": N, "passed": N, "failed": N,
                     "healed_steps": N, "pass_rate": 0.xx },
        "failures": [ { "feature": ..., "scenario": ..., ... }, ... ]
    }
    """
    history = load_history()
    history.append(run_entry)
    save_history(history)

def has_failed_before(feature, scenario, step_name, current_run_id=None):
    """Check if a step has failed in any previous run (excluding current_run_id).

    Supports both legacy flat format and new nested run format.
    """
    history = load_history()

    for entry in history:
        # New format: entry has "failures" array
        if "failures" in entry:
            if current_run_id and entry.get("run_id") == current_run_id:
                continue
            for failure in entry.get("failures", []):
                if (failure.get("feature") == feature and
                    failure.get("scenario") == scenario and
                    failure.get("step_name") == step_name):
                    return True
        else:
            # Legacy flat format
            if current_run_id and entry.get("run_id") == current_run_id:
                continue
            if (entry.get("feature") == feature and
                entry.get("scenario") == scenario and
                entry.get("step_name") == step_name):
                return True

    return False
