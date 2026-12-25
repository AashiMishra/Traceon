
import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

from code_retriever import search_code_semantic


load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY is missing from .env")

client = genai.Client(api_key=API_KEY)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class PatchResult(BaseModel):
    file_path: str
    explanation: str
    suggested_patch: str
    tests_to_run: list[str]
    confidence: float = Field(ge=0, le=1)


def find_relevant_source(investigation):

    query = f"""
    Incident: {investigation.get('incident_summary', '')}
    Cause: {investigation.get('likely_cause', '')}
    Find the relevant source code responsible for this issue.
    """

    results = search_code_semantic(query=query, top_k=5)

    if not results:
        raise ValueError("No relevant source code found.")

    best_result = results[0]

    relative_path = Path(best_result["file"])
    source_path = (PROJECT_ROOT / relative_path).resolve()

    if not source_path.is_relative_to(PROJECT_ROOT):
        raise ValueError("Invalid source file path.")

    if not source_path.is_file():
        raise FileNotFoundError(str(source_path))

    source_code = source_path.read_text(encoding="utf-8")

    return {
        "file_path": relative_path.as_posix(),
        "source_code": source_code,
        "retrieval_results": results
    }


def generate_suggested_patch(investigation):

    source = find_relevant_source(investigation)

    prompt = f"""
You are Traceon, an AI software incident investigator.

Generate a minimal proposed code fix.

INVESTIGATION:
{investigation}

TARGET FILE:
{source['file_path']}

SOURCE CODE:
{source['source_code']}

RETRIEVED CONTEXT:
{source['retrieval_results']}

RULES:

1. Inspect the actual source code.
2. Identify the relevant faulty logic.
3. Generate a valid unified diff.
4. Use the exact target file path in the diff.
5. Explain the proposed change.
6. Include tests to run.
7. Do not invent existing functions or variables.
8. Do not claim that the patch has been tested.
9. Do not modify files.
10. If the evidence is insufficient, return an empty patch
    and explain why.
"""

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.2,
            response_mime_type="application/json",
            response_schema=PatchResult,
        ),
    )

    if response.parsed:
        return response.parsed

    if response.text:
        return PatchResult.model_validate_json(response.text)

    raise ValueError("Gemini returned an empty patch response.")


if __name__ == "__main__":

    test_investigation = {
        "incident_summary": (
            "The /discount endpoint calculates an incorrect final price."
        ),
        "likely_cause": (
            "The discount percentage is multiplied directly by the price "
            "without dividing by 100."
        ),
        "confidence": 0.95,
        "evidence_ids": [],
        "recommended_checks": [
            "Test a 10 percent discount on a price of 1000.",
            "Verify the final price is 900."
        ]
    }

    print("\nGenerating suggested code patch...")

    result = generate_suggested_patch(test_investigation)

    print("\n========== TRACEON SUGGESTED PATCH ==========")
    print(result.model_dump_json(indent=2))
