from fastapi import FastAPI
from pydantic import BaseModel
import requests
import os

from prompts.gherkin_prompt import build_gherkin_prompt

app = FastAPI()

# Path where generated .feature files will be dropped
OUTPUT_DIR = "D:/VSCODE/qapipeline/dummysite/tests/generated"

class GenerateRequest(BaseModel):
    feature_name: str
    feature_description: str

@app.post("/generate-tests")
async def generate_tests(request: GenerateRequest):
    # Build the prompt
    prompt = build_gherkin_prompt(request.feature_name, request.feature_description)

    # Call Ollama
    ollama_response = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model": "mistral",
            "prompt": prompt,
            "stream": False
        }
    )

    raw = ollama_response.json()["response"].strip()

    # Clean up any accidental markdown wrapping
    if raw.startswith("```"):
        parts = raw.split("```")
        raw = parts[1] if len(parts) > 1 else raw
        if raw.startswith("gherkin"):
            raw = raw[7:]
        raw = raw.strip()

    # Save to dummysite/tests/generated/
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    filename = request.feature_name.lower().replace(" ", "_") + ".feature"
    filepath = os.path.join(OUTPUT_DIR, filename)

    with open(filepath, "w") as f:
        f.write(raw)

    return {
        "status": "success",
        "file": filepath,
        "gherkin": raw
    }

@app.get("/health")
async def health():
    return {"status": "ok"}