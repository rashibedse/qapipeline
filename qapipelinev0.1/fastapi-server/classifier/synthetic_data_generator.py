"""Generate synthetic training data for failure classification."""

import json
import random
from typing import List, Dict

class SyntheticDataGenerator:
    """
    Generate synthetic test failures using REAL Playwright/Cucumber error
    string patterns — so the classifier trains on data shaped like actual failures.
    """

    TIMEOUT_ERRORS = [
        "Error: function timed out, ensure the promise resolves within 5000 milliseconds",
        "Error: function timed out, ensure the promise resolves within 8000 milliseconds",
        "TimeoutError: page.waitForURL: Timeout 5000ms exceeded",
        "TimeoutError: locator.fill: Timeout 5000ms exceeded",
        "TimeoutError: locator.click: Timeout 5000ms exceeded",
        "Error: Timeout 5000ms exceeded waiting for element",
    ]

    ASSERTION_ERRORS = [
        "Error: Expected an error message for \"email\" but none was visible",
        "Error: Expected an error message for \"password\" but none was visible",
        "Error: Expected to be logged in but no success signal found",
        "Error: Expected to stay on login page but was redirected",
        "Error: Could not find input field for \"email\" using any locator strategy",
        "Error: Could not find input field for \"password\" using any locator strategy",
    ]

    CONNECTION_ERRORS = [
        "Error: connect ECONNREFUSED 127.0.0.1:3000",
        "Error: connect ECONNREFUSED ::1:3000",
        "FetchError: request to http://localhost:3000 failed",
        "NetworkError: Failed to fetch",
        "Error: net::ERR_CONNECTION_REFUSED",
    ]

    def generate_dataset(self, num_samples: int = 500) -> List[Dict]:
        samples = []
        samples.extend(self._generate_flaky(int(num_samples * 0.25)))
        samples.extend(self._generate_real_bug(int(num_samples * 0.35)))
        samples.extend(self._generate_regression(int(num_samples * 0.20)))
        samples.extend(self._generate_environment(int(num_samples * 0.20)))
        random.shuffle(samples)
        return samples

    def _generate_flaky(self, count: int) -> List[Dict]:
        """
        Flaky: timeout errors, sometimes heals, retries > 0,
        failure_rate 0.2-0.8, high time_taken_ms
        Key distinguisher vs real_bug: retry_count > 0, healed sometimes True,
        failure_rate < 1.0, error is timeout not assertion
        """
        samples = []
        for _ in range(count):
            samples.append({
                "error_type": random.choice(self.TIMEOUT_ERRORS),
                "step_index": random.randint(2, 5),
                "healed": random.choice([True, False, False]),
                "retry_count": random.randint(1, 3),
                "time_taken_ms": random.randint(5000, 60000),
                "same_step_failed_before": random.choice([True, True, False]),
                "failure_rate": random.uniform(0.2, 0.8),
                "label": "flaky"
            })
        return samples

    def _generate_real_bug(self, count: int) -> List[Dict]:
        """
        Real bug: assertion errors, never heals, 0 retries, failure_rate=1.0,
        low time_taken_ms (fast fail), same_step_failed_before True OR False
        Key distinguisher: assertion error + failure_rate=1.0 + retry_count=0
        """
        samples = []
        for _ in range(count):
            samples.append({
                "error_type": random.choice(self.ASSERTION_ERRORS),
                "step_index": random.randint(1, 5),
                "healed": False,
                "retry_count": 0,
                # FIX: real bugs can be first-time OR recurring —
                # don't require same_step_failed_before=True, that's what
                # was confusing the model with real data where it's always False
                "time_taken_ms": random.randint(10, 300),
                "same_step_failed_before": random.choice([True, False]),
                "failure_rate": 1.0,
                "label": "real_bug"
            })
        return samples

    def _generate_regression(self, count: int) -> List[Dict]:
        """
        Regression: assertion errors, never heals, 0 retries, failure_rate=1.0,
        same_step_failed_before=False (newly broken step)
        Key distinguisher from real_bug: always same_step_failed_before=False
        """
        samples = []
        for _ in range(count):
            samples.append({
                "error_type": random.choice(self.ASSERTION_ERRORS),
                "step_index": random.randint(1, 3),
                "healed": False,
                "retry_count": 0,
                "time_taken_ms": random.randint(10, 300),
                "same_step_failed_before": False,
                "failure_rate": 1.0,
                "label": "regression"
            })
        return samples

    def _generate_environment(self, count: int) -> List[Dict]:
        """
        Environment: connection errors OR very high timeout (browser launch),
        high time_taken_ms is the strongest signal
        Key distinguisher: time_taken_ms > 30000 OR connection error type
        """
        samples = []
        for _ in range(count):
            is_browser_launch = random.random() < 0.4
            samples.append({
                "error_type": random.choice(
                    self.TIMEOUT_ERRORS if is_browser_launch
                    else self.CONNECTION_ERRORS
                ),
                "step_index": random.randint(0, 1),
                "healed": False,
                "retry_count": 0,
                "time_taken_ms": random.randint(30000, 120000),
                "same_step_failed_before": False,
                "failure_rate": random.uniform(0.5, 1.0),
                "label": "environment"
            })
        return samples

    def save_to_file(self, samples: List[Dict], filepath: str) -> None:
        with open(filepath, 'w') as f:
            json.dump(samples, f, indent=2)
        print(f"✓ Saved {len(samples)} synthetic samples to {filepath}")