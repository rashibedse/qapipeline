"""
Parses cucumber results.json into feature vectors for the failure classifier.
"""

import json
from pathlib import Path


ERROR_TYPE_MAP = [
    ("timed out",            "timeout"),
    ("timeout",              "timeout"),
    ("assertion",            "assertion"),
    ("Expected an error",    "assertion"),
    ("but none was visible", "assertion"),
    ("no success signal",    "assertion"),
    ("connection",           "connection"),
    ("network",              "connection"),
    ("ECONNREFUSED",         "connection"),
    ("Cannot read",          "assertion"),
    ("not found",            "assertion"),
]

def detect_error_type(error_message: str) -> str:
    """Human-readable error type label — used for display only."""
    if not error_message:
        return "unknown"
    for keyword, label in ERROR_TYPE_MAP:
        if keyword.lower() in error_message.lower():
            return label
    return "unknown"


def parse_results(results_json_path: str, history_path: str = None) -> list[dict]:
    """
    Read results.json and return a list of failure dicts.
    Each dict has:
      - classifier_features: what gets passed to classify()
      - metadata: for display in the API response
    """
    with open(results_json_path) as f:
        results = json.load(f)

    # Build history index from previous run
    history_failures = set()
    history_total = {}
    history_failed = {}

    if history_path and Path(history_path).exists():
        with open(history_path) as f:
            history = json.load(f)
        for feature in history:
            for scenario in feature.get("elements", []):
                for step in scenario.get("steps", []):
                    if step.get("hidden"):
                        continue
                    name = step.get("name", "")
                    status = step.get("result", {}).get("status", "")
                    history_total[name] = history_total.get(name, 0) + 1
                    if status == "failed":
                        history_failures.add(name)
                        history_failed[name] = history_failed.get(name, 0) + 1

    failures = []

    for feature in results:
        feature_name = feature.get("name", "unknown")

        for scenario in feature.get("elements", []):
            scenario_name = scenario.get("name", "unknown")
            steps = scenario.get("steps", [])

            # include hidden hooks for step_index so Before hook failures get index 0
            all_steps = steps
            visible_steps = [s for s in steps if not s.get("hidden")]

            for step_index, step in enumerate(visible_steps):
                result = step.get("result", {})
                status = result.get("status", "")

                if status != "failed":
                    continue

                step_name = step.get("name", "")
                error_message = result.get("error_message", "")
                duration_ns = result.get("duration", 0)

                total = history_total.get(step_name, 1)
                failed_count = history_failed.get(step_name, 0)
                failure_rate = failed_count / total if total > 0 else 0.0

                failures.append({
                    # FIX: pass raw error_message as error_type so
                    # extract_features() in failure_classifier.py can do its
                    # own 'timeout in error_text' detection correctly.
                    # detect_error_type() is only used for display below.
                    "error_type":              error_message,
                    "step_index":              step_index,
                    "healed":                  False,
                    "retry_count":             0,
                    "time_taken_ms":           duration_ns / 1_000_000,
                    "same_step_failed_before": step_name in history_failures,
                    "failure_rate":            failure_rate,

                    # metadata — for display in /classify-results response
                    "feature":            feature_name,
                    "scenario":           scenario_name,
                    "step":               step_name,
                    "keyword":            step.get("keyword", "").strip(),
                    "status":             status,
                    "error_message":      error_message,
                    "error_type_display": detect_error_type(error_message),
                    "duration_ms":        duration_ns / 1_000_000,
                })

    return failures