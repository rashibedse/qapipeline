"""Generate synthetic training data for failure classification."""

import json
import random
from typing import List, Dict

class SyntheticDataGenerator:
    """Generate synthetic test failures with realistic distributions."""
    
    def generate_dataset(self, num_samples: int = 500) -> List[Dict]:
        """Generate synthetic failures with balanced distribution."""
        samples = []
        
        # FLAKY: 25%
        flaky_count = int(num_samples * 0.25)
        samples.extend(self._generate_flaky(flaky_count))
        
        # REAL_BUG: 35%
        bug_count = int(num_samples * 0.35)
        samples.extend(self._generate_real_bug(bug_count))
        
        # REGRESSION: 20%
        regression_count = int(num_samples * 0.20)
        samples.extend(self._generate_regression(regression_count))
        
        # ENVIRONMENT: 20%
        env_count = int(num_samples * 0.20)
        samples.extend(self._generate_environment(env_count))
        
        random.shuffle(samples)
        return samples
    
    def _generate_flaky(self, count: int) -> List[Dict]:
        """Generate flaky test failures."""
        samples = []
        for _ in range(count):
            samples.append({
                "error_type": random.choice([
                    "Timeout waiting for element",
                    "StaleElementReferenceException",
                    "ElementNotVisibleError"
                ]),
                "step_index": random.randint(2, 5),
                "healed": random.choice([True, False, False]),
                "retry_count": random.randint(1, 3),
                "time_taken_ms": random.randint(5000, 60000),
                "same_step_failed_before": True,
                "failure_rate": random.uniform(0.2, 0.8),
                "label": "flaky"
            })
        return samples
    
    def _generate_real_bug(self, count: int) -> List[Dict]:
        """Generate real bug failures."""
        samples = []
        for _ in range(count):
            samples.append({
                "error_type": random.choice([
                    "AssertionError: Expected text not found",
                    "InvalidCredentialsError",
                    "AssertionError: Button click failed"
                ]),
                "step_index": random.randint(1, 5),
                "healed": False,
                "retry_count": 0,
                "time_taken_ms": random.randint(2000, 15000),
                "same_step_failed_before": True,
                "failure_rate": 1.0,
                "label": "real_bug"
            })
        return samples
    
    def _generate_regression(self, count: int) -> List[Dict]:
        """Generate regression failures."""
        samples = []
        for _ in range(count):
            samples.append({
                "error_type": "AssertionError: Expected text not found",
                "step_index": random.randint(1, 3),
                "healed": False,
                "retry_count": 0,
                "time_taken_ms": random.randint(3000, 20000),
                "same_step_failed_before": False,
                "failure_rate": 1.0,
                "label": "regression"
            })
        return samples
    
    def _generate_environment(self, count: int) -> List[Dict]:
        """Generate environment/infrastructure failures."""
        samples = []
        for _ in range(count):
            samples.append({
                "error_type": random.choice([
                    "ConnectionRefusedError",
                    "NetworkTimeoutError",
                    "DatabaseConnectionError"
                ]),
                "step_index": 1,
                "healed": False,
                "retry_count": 0,
                "time_taken_ms": random.randint(30000, 120000),
                "same_step_failed_before": False,
                "failure_rate": random.uniform(0.5, 1.0),
                "label": "environment"
            })
        return samples
    
    def save_to_file(self, samples: List[Dict], filepath: str) -> None:
        """Save synthetic data to JSON file."""
        with open(filepath, 'w') as f:
            json.dump(samples, f, indent=2)
        print(f"✓ Saved {len(samples)} synthetic samples to {filepath}")