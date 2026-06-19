from fastapi import FastAPI, Body
from prompts.heal_prompt import build_heal_prompt
from pydantic import BaseModel
import requests
import os
import sys
from bs4 import BeautifulSoup
from pathlib import Path
from prompts.gherkin_prompt import build_gherkin_prompt
from prompts.steps_prompt import build_steps_prompt
import json
import uuid
from datetime import datetime
from classifier.failure_classifier import FailureClassifier
from classifier.synthetic_data_generator import SyntheticDataGenerator
from history_manager import append_failure, append_run, load_history

app = FastAPI()

BASE_DIR = Path(__file__).resolve().parents[2]
OUTPUT_DIR = os.getenv("OUTPUT_DIR", str(BASE_DIR / "dummysite/tests/generated"))
STEPS_DIR = os.getenv("STEPS_DIR", str(BASE_DIR / "qapipelinev0.1/cucumber-runner/step-definitions"))
BASE_URL = os.getenv("BASE_URL", "http://localhost:3000/login.html")

# FIX: model name is now env-configurable — switch to qwen (or any pulled model)
# without touching code. Default is qwen2.5-coder which handles code well.
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5-coder")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate")


class GenerateRequest(BaseModel):
    feature_name: str
    feature_description: str

class HealSelectorRequest(BaseModel):
    field: str        # e.g. "email", "password"
    dom: str          # page HTML snapshot sent from the test runner
    context: str = "" # optional: the step text that failed, for logging


class GenerateStepsRequest(BaseModel):
    feature_name: str
    gherkin: str
    page_url: str | None = None

# FIX: classify_failure had `failure: dict` as a bare param — FastAPI treats
# that as a query param, not a body. Proper Pydantic model fixes 422 errors.
class FailureRequest(BaseModel):
    error_type: str = "unknown"
    step_index: int = 1
    healed: bool = False
    retry_count: int = 0
    time_taken_ms: float = 0.0
    same_step_failed_before: bool = False
    failure_rate: float = 0.0
    healing_layer: str = "none"


def call_ollama(prompt: str) -> str:
    response = requests.post(
        OLLAMA_URL,
        json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False}
    )
    response.raise_for_status()
    raw = response.json()["response"].strip()

    if raw.startswith("```"):
        parts = raw.split("```")
        raw = parts[1] if len(parts) > 1 else raw
        for prefix in ["javascript", "js", "gherkin"]:
            if raw.startswith(prefix):
                raw = raw[len(prefix):]
        raw = raw.strip()

    return raw


def scrape_page(url: str) -> str | None:
    try:
        res = requests.get(url, timeout=5)
        res.raise_for_status()
        soup = BeautifulSoup(res.text, "html.parser")

        for tag in soup(["script", "style", "meta", "link", "head"]):
            tag.decompose()

        main = soup.find("main") or soup.find("body") or soup

        # FIX: str(main)[:3000] cuts mid-tag, feeding malformed HTML to the LLM.
        # Serialize the truncated soup properly instead.
        html = str(main)
        if len(html) <= 3000:
            return html

        # Re-parse a truncated version and let BeautifulSoup close open tags
        truncated = BeautifulSoup(html[:3000], "html.parser")
        return str(truncated)

    except Exception:
        return None


@app.post("/generate-tests")
async def generate_tests(request: GenerateRequest):
    try:
        prompt = build_gherkin_prompt(request.feature_name, request.feature_description)
        raw = call_ollama(prompt)

        os.makedirs(OUTPUT_DIR, exist_ok=True)
        filename = request.feature_name.lower().replace(" ", "_") + ".feature"
        filepath = os.path.join(OUTPUT_DIR, filename)

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(raw)

        return {"status": "success", "file": filepath, "gherkin": raw}

    except requests.RequestException as e:
        return {"status": "error", "message": f"Ollama unreachable: {str(e)}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@app.post("/generate-steps")
async def generate_steps(request: GenerateStepsRequest):
    try:
        page_html = None
        if request.page_url:
            page_html = scrape_page(request.page_url)

        prompt = build_steps_prompt(request.gherkin, BASE_URL, page_html)
        raw = call_ollama(prompt)

        os.makedirs(STEPS_DIR, exist_ok=True)
        filename = request.feature_name.lower().replace(" ", "_") + ".steps.js"
        filepath = os.path.join(STEPS_DIR, filename)

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(raw)

        return {"status": "success", "file": filepath, "steps": raw}

    except requests.RequestException as e:
        return {"status": "error", "message": f"Ollama unreachable: {str(e)}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


# ============ STAGE 4: FAILURE CLASSIFICATION ============

@app.post("/generate-synthetic-data")
async def generate_synthetic_data_endpoint(num_samples: int = 500):
    try:
        generator = SyntheticDataGenerator()
        samples = generator.generate_dataset(num_samples=num_samples)

        output_path = os.path.join(os.path.dirname(__file__), "classifier/data/synthetic_failures.json")
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(samples, f, indent=2)

        return {
            "status": "success",
            "file": output_path,
            "distribution": {
                label: sum(1 for s in samples if s["label"] == label)
                for label in ["flaky", "real_bug", "regression", "environment"]
            }
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


@app.post("/train-classifier")
async def train_classifier_endpoint(data_file: str = None):
    try:
        if data_file is None:
            data_file = os.path.join(os.path.dirname(__file__), "classifier/data/synthetic_failures.json")

        if not os.path.exists(data_file):
            return {"status": "error", "message": f"Data file not found: {data_file}"}

        with open(data_file) as f:
            training_data = json.load(f)

        classifier = FailureClassifier()
        metrics = classifier.train(training_data)

        return {"status": "success", "metrics": metrics}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@app.post("/classify-failure")
async def classify_failure_endpoint(failure: FailureRequest):
    # FIX: was `failure: dict` — FastAPI can't parse a bare dict from the JSON
    # body, causing 422 Unprocessable Entity on every call. Pydantic model fixes this.
    try:
        classifier = FailureClassifier()
        result = classifier.classify(failure.model_dump())
        return {"status": "success", "result": result}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@app.get("/classifier-metrics")
async def get_classifier_metrics():
    try:
        classifier = FailureClassifier()
        # FIX: was checking classifier.model is None right after __init__,
        # but __init__ calls load_model() — so this check was always wrong.
        # Now we check after load_model() has had a chance to populate it.
        if classifier.model is None:
            return {"status": "error", "message": "Model not trained. Call /train-classifier first."}

        importance = classifier.get_feature_importance()
        return {"status": "success", "feature_importance": importance}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@app.post("/evaluate-classifier")
async def evaluate_classifier_endpoint(test_file: str = None):
    try:
        if test_file is None:
            test_file = os.path.join(os.path.dirname(__file__), "classifier/data/synthetic_failures.json")

        if not os.path.exists(test_file):
            return {"status": "error", "message": f"Test file not found: {test_file}"}

        with open(test_file) as f:
            test_data = json.load(f)

        classifier = FailureClassifier()
        metrics = classifier.evaluate(test_data)

        return {"status": "success", "metrics": metrics}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@app.get("/health")
async def health():
    model_ready = os.path.exists(
        os.path.join(os.path.dirname(__file__), "classifier/models/classifier_model.pkl")
    )
    return {
        "status": "ok",
        "ollama_model": OLLAMA_MODEL,
        "model_trained": model_ready,
    }


# ============ UNIVERSAL STEPS GENERATOR ============

from prompts.universal_prompt import build_universal_prompt
from universal_template import build_universal_steps

class GenerateUniversalRequest(BaseModel):
    pages: list[str]  # list of URLs to scrape
    output_path: str | None = None  # optional override for output file path

@app.post("/generate-universal-steps")
async def generate_universal_steps(request: GenerateUniversalRequest):
    """
    Scrape provided page URLs, extract field/value/path data via LLM,
    and generate a universal.steps.js slotted from a fixed template.
    No LLM code generation — just data extraction.
    """
    try:
        # Step 1: scrape all pages
        pages_html = {}
        for url in request.pages:
            html = scrape_page(url)
            if html:
                # derive a friendly name from the URL filename
                name = url.rstrip("/").split("/")[-1].replace(".html", "")
                pages_html[name] = html

        if not pages_html:
            return {"status": "error", "message": "Could not scrape any of the provided URLs"}

        # Step 2: ask LLM to extract field data as JSON (not generate code)
        prompt = build_universal_prompt(pages_html)
        raw = call_ollama(prompt)

        # Step 3: parse the JSON — strip any accidental markdown fences
        clean = raw.strip()
        if clean.startswith("```"):
            clean = clean.split("```")[1]
            if clean.startswith("json"):
                clean = clean[4:]
            clean = clean.strip()

        extracted = json.loads(clean)

        # Step 4: slot into hardcoded template — no LLM code generation
        steps_js = build_universal_steps(extracted)

        # Step 5: write to file
        out_path = request.output_path or os.path.join(
            str(BASE_DIR / "qapipelinev0.1/cucumber-runner/step-definitions"),
            "universal.steps.js"
        )
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(steps_js)

        return {
            "status": "success",
            "file": out_path,
            "extracted": extracted,
            "steps_preview": steps_js[:500] + "..."
        }

    except json.JSONDecodeError as e:
        return {"status": "error", "message": f"LLM returned invalid JSON: {str(e)}", "raw": raw}
    except requests.RequestException as e:
        return {"status": "error", "message": f"Ollama unreachable: {str(e)}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


# ============ RESULTS.JSON → CLASSIFIER ============

from results_parser import parse_results, enrich_failures_with_healing, compute_run_summary

RESULTS_PATH = os.getenv(
    "RESULTS_PATH",
    str(BASE_DIR / "qapipelinev0.1/cucumber-runner/results.json")
)
HEALING_LOG_PATH = str(BASE_DIR / "qapipelinev0.1/cucumber-runner/step-definitions/healing_log.json")
RUN_META_PATH = str(BASE_DIR / "qapipelinev0.1/cucumber-runner/run_meta.json")

class ClassifyResultsRequest(BaseModel):
    results_path: str | None = None   # override default path

@app.post("/classify-results")
async def classify_results_endpoint(request: ClassifyResultsRequest = ClassifyResultsRequest()):
    """
    Parse results.json from the cucumber runner, extract failed steps,
    classify each one using the trained RandomForest classifier,
    and persist the run with summary + enriched classifications.
    """
    try:
        results_file = request.results_path or RESULTS_PATH

        if not os.path.exists(results_file):
            return {"status": "error", "message": f"results.json not found at {results_file}"}

        # Step 1: read run_id from runner metadata or generate one
        run_id = None
        if os.path.exists(RUN_META_PATH):
            with open(RUN_META_PATH) as f:
                meta = json.load(f)
                run_id = meta.get("run_id")

        if not run_id:
            run_id = str(uuid.uuid4())

        # Step 2: parse results.json into classifier feature dicts
        failures = parse_results(results_file, run_id)

        # Step 3: compute run summary (total/pass/fail) from raw results
        run_summary = compute_run_summary(results_file)

        # Step 4: enrich failures with healing data from healing_log.json
        failures = enrich_failures_with_healing(failures, run_id, HEALING_LOG_PATH)

        # Step 5: count healed steps from healing_log.json (not from failures)
        healed_steps = 0
        if os.path.exists(HEALING_LOG_PATH):
            with open(HEALING_LOG_PATH) as f:
                try:
                    all_events = json.load(f)
                    healed_steps = sum(
                        1 for e in all_events
                        if e.get("run_id") == run_id and e.get("result") == "pass"
                    )
                except (json.JSONDecodeError, Exception):
                    pass

        run_summary["healed_steps"] = healed_steps

        if not failures:
            run_entry = {
                "run_id": run_id,
                "timestamp": datetime.now().isoformat(),
                "summary": run_summary,
                "failures": [],
            }
            append_run(run_entry)
            return {
                "status": "success",
                "message": "No failures found in results.json",
                "run_id": run_id,
                "summary": run_summary,
                "classifications": []
            }

        # Step 6: classify each failure
        classifier = FailureClassifier()
        if classifier.model is None:
            return {"status": "error", "message": "Classifier not trained. Call /train-classifier first."}

        classifications = []
        class_counts = {"flaky": 0, "real_bug": 0, "regression": 0, "environment": 0, "unknown": 0}
        classified_failures = []

        for failure in failures:
            features = {
                "error_type":              failure["error_type"],
                "step_index":              failure["step_index"],
                "healed":                  failure["healed"],
                "retry_count":             failure["retry_count"],
                "time_taken_ms":           failure["time_taken_ms"],
                "same_step_failed_before": failure["same_step_failed_before"],
                "failure_rate":            failure["failure_rate"],
            }

            result = classifier.classify(features)
            label = result.get("classification", "unknown")
            class_counts[label] = class_counts.get(label, 0) + 1

            classified_failures.append({
                "run_id":         run_id,
                "timestamp":      datetime.now().isoformat(),
                "feature":        failure["feature"],
                "scenario":       failure["scenario"],
                "step_name":      failure["step"],
                "step_index":     failure["step_index"],
                "status":         "failed",
                "error_type":     failure["error_type_display"],
                "healed":         failure["healed"],
                "healing_layer":  failure.get("healing_layer", "none"),
                "retry_count":    failure["retry_count"],
                "time_taken_ms":  failure["time_taken_ms"],
                "classification": label,
            })

            error_msg = failure["error_message"]
            classifications.append({
                "feature":        failure["feature"],
                "scenario":       failure["scenario"],
                "step":           failure["step"],
                "keyword":        failure["keyword"],
                "duration_ms":    round(failure["duration_ms"], 2),
                "error_type":     failure["error_type_display"],
                "error_message":  error_msg[:120] + "..." if len(error_msg) > 120 else error_msg,
                "classification": label,
                "confidence":     round(result.get("confidence", 0.0), 3),
                "scores":         {k: round(v, 3) for k, v in result.get("scores", {}).items()},
                "healed":         failure["healed"],
                "healing_layer":  failure.get("healing_layer", "none"),
            })

        # Step 7: persist as a single run entry (not individual failures)
        run_entry = {
            "run_id": run_id,
            "timestamp": datetime.now().isoformat(),
            "summary": run_summary,
            "failures": classified_failures,
        }
        append_run(run_entry)

        return {
            "status": "success",
            "run_id": run_id,
            "total_failures": len(classifications),
            "summary": {**run_summary, "classifications": class_counts},
            "classifications": classifications
        }

    except Exception as e:
        return {"status": "error", "message": str(e)}


@app.get("/run-history")
async def get_run_history():
    """Return all persisted run entries for the Analytics dashboard."""
    try:
        history = load_history()
        # Return only summary-level data for the trend charts
        runs = []
        for entry in history:
            if "summary" in entry:
                runs.append({
                    "run_id": entry["run_id"],
                    "timestamp": entry["timestamp"],
                    "summary": entry["summary"],
                    "failure_count": len(entry.get("failures", [])),
                })
            else:
                # Legacy flat records — skip or convert
                continue
        return {"status": "success", "runs": runs}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@app.post("/heal-selector")
async def heal_selector(request: HealSelectorRequest):
    ##Layer 3 self-healing endpoint.
    ##Called by universal.steps.js when layers 1 & 2 both fail to find an element.
    ##Returns the best Playwright locator string for the given field.
    
    try:
        # Truncate DOM to avoid overloading the 7B model context window
        dom_snippet = request.dom[:3000] if len(request.dom) > 3000 else request.dom
 
        prompt = build_heal_prompt(request.field, dom_snippet)
        raw = call_ollama(prompt)
 
        # Clean up — model sometimes adds quotes or newlines
        selector = raw.strip().strip('"').strip("'").strip()
 
        # Safety fallback if model returns garbage
        if not selector or len(selector) > 200:
            selector = f"locator('[name=\"{request.field}\"]')"
 
        # Log the healing attempt (visible in FastAPI terminal)
        print(f"[HEAL] field='{request.field}' → selector='{selector}' | step='{request.context}'")
 
        return {
            "status": "success",
            "field": request.field,
            "selector": selector,
            "context": request.context,
        }
 
    except requests.RequestException as e:
        return {"status": "error", "message": f"Ollama unreachable: {str(e)}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}