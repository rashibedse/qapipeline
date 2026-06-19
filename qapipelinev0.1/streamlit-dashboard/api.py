"""HTTP client wrapper to the FastAPI backend used by Streamlit pages."""

from __future__ import annotations

from typing import Any, Optional
import requests

BASE_URL = "http://localhost:8000"
DEFAULT_TIMEOUT = 30


def _request(
    method: str,
    endpoint: str,
    *,
    params: Optional[dict] = None,
    json_body: Optional[dict] = None,
    timeout: int = DEFAULT_TIMEOUT,
) -> dict[str, Any]:
    url = f"{BASE_URL}{endpoint}"
    try:
        response = requests.request(
            method=method.upper(),
            url=url,
            params=params,
            json=json_body,
            timeout=timeout,
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        return {"status": "error", "message": str(e)}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def get(endpoint: str, params: Optional[dict] = None, timeout: int = DEFAULT_TIMEOUT):
    return _request("GET", endpoint, params=params, timeout=timeout)


def post(
    endpoint: str,
    json_body: Optional[dict] = None,
    params: Optional[dict] = None,
    timeout: int = DEFAULT_TIMEOUT,
):
    return _request("POST", endpoint, params=params, json_body=json_body, timeout=timeout)


def check_health():
    return get("/health", timeout=10)


# -------------------------
# Gherkin / step generation
# -------------------------

def generate_gherkin(feature_name: str, feature_description: str):
    return post(
        "/generate-tests",
        json_body={
            "feature_name": feature_name,
            "feature_description": feature_description,
        },
        timeout=120,
    )


def generate_steps(feature_name: str, gherkin: str, page_url: str | None = None):
    payload = {
        "feature_name": feature_name,
        "gherkin": gherkin,
    }
    if page_url and page_url.strip():
        payload["page_url"] = page_url.strip()

    return post("/generate-steps", json_body=payload, timeout=120)


def generate_universal_steps(pages: list[str], output_path: str | None = None):
    payload = {"pages": pages}
    if output_path and output_path.strip():
        payload["output_path"] = output_path.strip()

    return post("/generate-universal-steps", json_body=payload, timeout=120)


# -------------------------
# Failure classification
# -------------------------

def classify_failure(payload: dict):
    return post("/classify-failure", json_body=payload, timeout=30)


def get_metrics():
    return get("/classifier-metrics", timeout=30)


def get_run_history():
    return get("/run-history", timeout=30)


def train_classifier(data_file: str | None = None):
    params = {"data_file": data_file} if data_file else None
    return post("/train-classifier", params=params, timeout=120)


def evaluate_classifier(test_file: str | None = None):
    params = {"test_file": test_file} if test_file else None
    return post("/evaluate-classifier", params=params, timeout=120)


def generate_synthetic_data(num_samples: int = 500):
    return post("/generate-synthetic-data", params={"num_samples": num_samples}, timeout=120)