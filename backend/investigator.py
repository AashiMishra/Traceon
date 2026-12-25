
import os
import json

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

from database import anomalies_collection

from investigator_tools import (
    get_window_events,
    get_system_metrics,
    get_stack_traces,
    search_code,
    find_similar_incidents,
)

from evidence_verifier import verify_investigation
from incident_memory import save_incident


# Load environment variables
load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY is missing from .env")

client = genai.Client(api_key=API_KEY)


# Final investigation structure
class InvestigationResult(BaseModel):
    incident_summary: str
    likely_cause: str
    confidence: float = Field(ge=0, le=1)
    evidence_ids: list[str]
    recommended_checks: list[str]


# Map Gemini tool names to Python functions
TOOL_FUNCTIONS = {
    "get_window_events": get_window_events,
    "get_system_metrics": get_system_metrics,
    "get_stack_traces": get_stack_traces,
    "search_code": search_code,
    "find_similar_incidents": find_similar_incidents,
}


# Declare tools available to Gemini
FUNCTION_DECLARATIONS = [
    types.FunctionDeclaration(
        name="get_window_events",
        description="Retrieve monitoring events from the latest anomaly window.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={}
        ),
    ),

    types.FunctionDeclaration(
        name="get_system_metrics",
        description="Retrieve recent CPU and memory metrics.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={}
        ),
    ),

    types.FunctionDeclaration(
        name="get_stack_traces",
        description="Retrieve recent application exceptions and stack traces.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={}
        ),
    ),

    types.FunctionDeclaration(
        name="search_code",
        description="Search project source code for a specific keyword or text.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "query": types.Schema(
                    type=types.Type.STRING,
                    description="Text or keyword to search in source files."
                )
            },
            required=["query"]
        ),
    ),

    types.FunctionDeclaration(
        name="find_similar_incidents",
        description="Retrieve previously detected anomalies for comparison.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={}
        ),
    ),
]


def make_json_safe(data):
    return json.loads(json.dumps(data, default=str))


def execute_tool(function_call):

    tool_name = function_call.name

    if tool_name not in TOOL_FUNCTIONS:
        return {"error": "Unknown tool requested"}

    try:
        function = TOOL_FUNCTIONS[tool_name]

        arguments = dict(function_call.args or {})

        result = function(**arguments)

        return {
            "success": True,
            "result": make_json_safe(result)
        }

    except Exception as error:
        return {
            "success": False,
            "error": str(error)
        }


def get_latest_anomaly_context():

    anomaly = anomalies_collection.find_one(
        {},
        sort=[("window_start", -1)]
    )

    if not anomaly:
        return None

    return make_json_safe(anomaly)


def investigate_latest_incident():

    anomaly = get_latest_anomaly_context()

    if not anomaly:
        print("No anomalies found in MongoDB.")
        return None

    print("\nInvestigating anomaly:")
    print(json.dumps(anomaly, indent=2))

    prompt = f"""
You are Traceon, an AI software incident investigator.

Investigate the following detected anomaly.

ANOMALY:
{json.dumps(anomaly, indent=2)}

You have five tools available:

1. get_window_events
2. get_system_metrics
3. get_stack_traces
4. search_code
5. find_similar_incidents

Investigation instructions:

- Decide which tools are useful for this incident.
- Call tools when you need additional evidence.
- Compare monitoring events, system metrics and stack traces.
- Search source code when useful.
- Compare previous incidents when useful.
- Base your conclusions ONLY on retrieved evidence.
- Never invent evidence or evidence IDs.
- If the cause is uncertain, explicitly say it is unclear.
- Treat your conclusion as a hypothesis, not a confirmed root cause.
- Do not modify application code.

When investigation is complete, return:
incident_summary, likely_cause, confidence, evidence_ids,
recommended_checks.
"""

    contents = [prompt]

    tool_config = types.GenerateContentConfig(
        tools=[
            types.Tool(
                function_declarations=FUNCTION_DECLARATIONS
            )
        ],
        temperature=0.2,
    )

    MAX_ITERATIONS = 8

    # Gemini tool-calling loop
    for iteration in range(MAX_ITERATIONS):

        print(f"\nInvestigation round: {iteration + 1}")

        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=contents,
            config=tool_config,
        )

        if not response.candidates:
            raise ValueError("Gemini returned no candidates.")

        model_content = response.candidates[0].content

        if not model_content:
            raise ValueError("Gemini returned an empty response.")

        # Preserve Gemini's response in the conversation.
        contents.append(model_content)

        function_calls = [
            part.function_call
            for part in model_content.parts
            if part.function_call
        ]

        # No more tools requested: investigation is complete.
        if not function_calls:
            break

        function_responses = []

        for function_call in function_calls:

            print(f"Executing tool: {function_call.name}")

            result = execute_tool(function_call)

            function_responses.append(
                types.Part.from_function_response(
                    name=function_call.name,
                    response=result
                )
            )

        # Send tool results back to Gemini.
        contents.append(
            types.Content(
                role="user",
                parts=function_responses
            )
        )

    else:
        raise RuntimeError(
            "Investigation stopped: maximum tool iterations reached."
        )

    # Ask Gemini for the final structured investigation.
    final_prompt = """
The tool investigation is complete.

Return the final investigation as structured JSON.

Include:
- incident_summary
- likely_cause
- confidence (between 0 and 1)
- evidence_ids
- recommended_checks

Only include evidence IDs actually returned by the tools.
If evidence is insufficient, say the cause is unclear.
"""

    final_response = client.models.generate_content(
        model=MODEL_NAME,
        contents=contents + [final_prompt],
        config=types.GenerateContentConfig(
            temperature=0.2,
            response_mime_type="application/json",
            response_schema=InvestigationResult,
        ),
    )

    if final_response.parsed:
        result = final_response.parsed

    elif final_response.text:
        result = InvestigationResult.model_validate_json(
            final_response.text
        )

    else:
        raise ValueError("Gemini returned an empty final investigation.")

    # ------------------------------------------------
    # STEP 7: VERIFY INVESTIGATION EVIDENCE
    # ------------------------------------------------

    verification = verify_investigation(result)

    print("\n========== EVIDENCE VERIFICATION ==========")
    print("Verified:", verification["verified"])
    print("Valid IDs:", verification["verified_evidence_ids"])
    print("Rejected IDs:", verification["rejected_evidence_ids"])

    # Keep only evidence IDs that exist in MongoDB.
    result = InvestigationResult.model_validate(
        verification["investigation"]
    )

    print("\n========== TRACEON TOOL-CALLING INVESTIGATION ==========")
    print(result.model_dump_json(indent=2))

    # ------------------------------------------------
    # STEP 8.2: AUTOMATIC INCIDENT MEMORY SAVING
    # ------------------------------------------------

    try:
        save_incident(anomaly, result)

        print("\nIncident memory updated successfully.")

    except Exception as error:
        print("\nFailed to save incident memory:", str(error))

    return result


if __name__ == "__main__":
    investigate_latest_incident()
