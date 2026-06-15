"""
Parses cucumber results.json into feature vectors for the failure classifier.
"""

import json
from history_manager import has_failed_before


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


def parse_results(results_json_path: str) -> list[dict]:
    """
    Read results.json and return a list of failure dicts.
    Each dict has:
      - classifier_features: what gets passed to classify()
      - metadata: for display in the API response
    """
    with open(results_json_path) as f:
        results = json.load(f)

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
                    "same_step_failed_before": has_failed_before(feature_name, scenario_name, step_name),
                    "failure_rate":            0.0,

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