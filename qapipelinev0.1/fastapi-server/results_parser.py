"""
Parses cucumber results.json into feature vectors for the failure classifier.
"""

import json
import os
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


def parse_results(results_json_path: str, run_id: str | None = None) -> list[dict]:
    """
    Read results.json and return a list of failure dicts.
    Each dict has:
      - classifier_features: what gets passed to classify()
      - metadata: for display in the API response
    """
    with open(results_json_path) as f:
        results = json.load(f)

    # Count total and failed visible steps for a real failure_rate
    total_steps = 0
    failed_steps = 0
    for feature in results:
        for scenario in feature.get("elements", []):
            for step in scenario.get("steps", []):
                if step.get("hidden"):
                    continue
                total_steps += 1
                status = step.get("result", {}).get("status", "")
                if status == "failed":
                    failed_steps += 1

    failure_rate = failed_steps / total_steps if total_steps > 0 else 0.0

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
                    "same_step_failed_before": has_failed_before(feature_name, scenario_name, step_name, run_id),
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


def compute_run_summary(results_json_path: str) -> dict:
    """
    Compute run-level summary (total/pass/fail counts) from results.json.
    """
    with open(results_json_path) as f:
        results = json.load(f)

    total = 0
    passed = 0
    failed = 0

    for feature in results:
        for scenario in feature.get("elements", []):
            visible_steps = [s for s in scenario.get("steps", []) if not s.get("hidden")]
            for step in visible_steps:
                total += 1
                status = step.get("result", {}).get("status", "")
                if status == "passed":
                    passed += 1
                elif status == "failed":
                    failed += 1

    return {
        "total_tests": total,
        "passed": passed,
        "failed": failed,
        "pass_rate": round(passed / total, 4) if total > 0 else 0.0,
    }


def enrich_failures_with_healing(failures: list[dict],
                                  run_id: str | None,
                                  healing_log_path: str) -> list[dict]:
    """
    Join failure records with healing_log events by run_id + field name.
    Sets healed=True and healing_layer for failures that were healed.

    If run_id is None or healing_log is unavailable, returns failures unchanged.
    """
    if not run_id or not os.path.exists(healing_log_path):
        return failures

    with open(healing_log_path) as f:
        try:
            healing_events = json.load(f)
        except (json.JSONDecodeError, Exception):
            return failures

    run_events = [e for e in healing_events if e.get("run_id") == run_id and e.get("type") == "fill"]

    healed_by_field = {}
    for event in run_events:
        field = event.get("field")
        layer = event.get("layer", "none")
        result = event.get("result")
        if field and result == "pass":
            healed_by_field[field] = layer

    enriched = []
    for failure in failures:
        failure_copy = dict(failure)
        step_name = failure_copy.get("step", "")
        field = step_name.replace("I enter a valid ", "").replace("I enter an invalid ", "").strip()
        if field in healed_by_field:
            failure_copy["healed"] = True
            failure_copy["healing_layer"] = healed_by_field[field]
        enriched.append(failure_copy)

    return enriched