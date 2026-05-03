"""Failure classifier using sklearn RandomForest."""

import json
import joblib
import os
from typing import Dict, List
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import precision_recall_fscore_support, accuracy_score

class FailureClassifier:
    """Classify test failures using RandomForest."""
    
    def __init__(self, model_path: str = "classifier/models/classifier_model.pkl"):
        self.model_path = model_path
        self.model = None
        self.label_encoder = None
        self.feature_names = [
            "error_type_timeout",
            "error_type_assertion",
            "error_type_connection",
            "step_index",
            "healed",
            "retry_count",
            "time_taken_ms",
            "same_step_failed_before",
            "failure_rate"
        ]
        self.labels = ["flaky", "real_bug", "regression", "environment"]
        self.load_model()
    
    def extract_features(self, failure: Dict) -> List[float]:
        """Extract feature vector from failure."""
        error_text = failure.get('error_type', '').lower()
        
        return [
            1.0 if 'timeout' in error_text else 0.0,
            1.0 if 'assertion' in error_text else 0.0,
            1.0 if 'connection' in error_text or 'network' in error_text else 0.0,
            float(failure.get('step_index', 1)),
            1.0 if failure.get('healed', False) else 0.0,
            float(failure.get('retry_count', 0)),
            float(failure.get('time_taken_ms', 0)) / 1000.0,
            1.0 if failure.get('same_step_failed_before', False) else 0.0,
            float(failure.get('failure_rate', 0.0))
        ]
    
    def classify(self, failure: Dict) -> Dict:
        """Classify a single failure."""
        if self.model is None:
            return {
                "classification": "unknown",
                "confidence": 0.0,
                "message": "Model not trained"
            }
        
        features = [self.extract_features(failure)]
        prediction = self.model.predict(features)[0]
        probabilities = self.model.predict_proba(features)[0]
        
        classification = self.labels[prediction]
        confidence = float(probabilities[prediction])
        
        scores = {
            self.labels[i]: float(probabilities[i])
            for i in range(len(self.labels))
        }
        
        return {
            "classification": classification,
            "confidence": confidence,
            "scores": scores
        }
    
    def train(self, training_data: List[Dict]) -> Dict:
        """Train RandomForest on labeled failure data."""
        X = [self.extract_features(item) for item in training_data]
        y = [item['label'] for item in training_data]
        
        self.label_encoder = LabelEncoder()
        y_encoded = self.label_encoder.fit_transform(y)
        
        X_train, X_test, y_train, y_test = train_test_split(
            X, y_encoded, test_size=0.2, random_state=42, stratify=y_encoded
        )
        
        self.model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            min_samples_split=5,
            random_state=42
        )
        self.model.fit(X_train, y_train)
        
        y_pred = self.model.predict(X_test)
        accuracy = accuracy_score(y_test, y_pred)
        
        os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
        joblib.dump(self.model, self.model_path)
        
        return {
            "status": "success",
            "accuracy": float(accuracy),
            "train_size": len(X_train),
            "test_size": len(X_test)
        }
    
    def evaluate(self, test_data: List[Dict]) -> Dict:
        """Evaluate model on test data."""
        if self.model is None:
            return {"error": "Model not trained"}
        
        X = [self.extract_features(item) for item in test_data]
        y = [item['label'] for item in test_data]
        
        if not X or not y:
            return {"error": "No test data"}
        
        y_encoded = self.label_encoder.transform(y)
        y_pred = self.model.predict(X)
        
        precision, recall, f1, support = precision_recall_fscore_support(
            y_encoded, y_pred, labels=range(len(self.labels))
        )
        
        accuracy = accuracy_score(y_encoded, y_pred)
        
        feature_importance = dict(zip(
            self.feature_names,
            self.model.feature_importances_
        ))
        
        metrics = {
            "overall_accuracy": float(accuracy),
            "per_class": {}
        }
        
        for i, label in enumerate(self.labels):
            metrics["per_class"][label] = {
                "precision": float(precision[i]),
                "recall": float(recall[i]),
                "f1": float(f1[i]),
                "support": int(support[i])
            }
        
        metrics["feature_importance"] = {
            name: float(imp) 
            for name, imp in sorted(
                feature_importance.items(),
                key=lambda x: x[1],
                reverse=True
            )
        }
        
        return metrics
    
    def load_model(self) -> bool:
        """Load saved model from disk."""
        if os.path.exists(self.model_path):
            self.model = joblib.load(self.model_path)
            print(f"✓ Loaded model from {self.model_path}")
            return True
        return False
    
    def get_feature_importance(self) -> Dict:
        """Get feature importance."""
        if self.model is None:
            return {}
        
        return dict(zip(
            self.feature_names,
            self.model.feature_importances_
        ))