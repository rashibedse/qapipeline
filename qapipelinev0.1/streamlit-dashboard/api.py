import requests

BASE_URL = "http://localhost:8000"

def generate_gherkin(feature_name, description):
    response = requests.post(
        f"{BASE_URL}/generate-tests",
        json={
            "feature_name": feature_name,
            "feature_description": description
        }
    )
    return response.json()


def generate_steps(feature_name, gherkin, page_url):
    response = requests.post(
        f"{BASE_URL}/generate-steps",
        json={
            "feature_name": feature_name,
            "gherkin": gherkin,
            "page_url": page_url
        }
    )
    return response.json()


def classify_failure(payload):
    response = requests.post(
        f"{BASE_URL}/classify-failure",
        json=payload
    )
    return response.json()


def get_metrics():
    response = requests.get(
        f"{BASE_URL}/classifier-metrics"
    )
    return response.json()


def generate_data():
    response = requests.post(
        f"{BASE_URL}/generate-synthetic-data"
    )
    return response.json()