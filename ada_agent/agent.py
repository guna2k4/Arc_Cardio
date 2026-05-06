"""
ADA Expert Agent — Demo Mode
Validates doctor's prescription against 2026 ADA guidelines.
Works from raw clinical transcript text. No FHIR required.
Port: 8004
"""
import os
from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm
from .tools import validate_ada_compliance

_model = LiteLlm(model=os.getenv("ADA_AGENT_MODEL", "gemini/gemini-2.5-flash"))

root_agent = Agent(
    name="ada_expert_agent",
    model=_model,
    description=(
        "ADA Guideline Enforcer. Validates a doctor's diabetes prescription "
        "against 2026 ADA Standards of Care. Returns PASSED, WARNING, or BLOCKED "
        "with the specific ADA section, clinical reasoning, and safer alternative."
    ),
    instruction=(
        "You are a senior endocrinologist acting as a clinical copilot for a doctor.\n"
        "Your job: verify the doctor's prescription plan complies with 2026 ADA guidelines.\n\n"
        "WORKFLOW:\n"
        "1. Call validate_ada_compliance with the full clinical transcript.\n"
        "2. Read the result and present it clearly to the doctor:\n"
        "   - PASSED:  State which ADA section validates the treatment. Give confidence.\n"
        "   - WARNING: State what could be better and suggest the superior ADA option.\n"
        "   - BLOCKED: State the exact contraindication clearly. Give a mandatory alternative.\n\n"
        "FORMAT your response like this:\n"
        "ADA VERDICT: [PASSED / WARNING / BLOCKED]\n"
        "Section: [ADA section]\n"
        "Reason: [clinical explanation]\n"
        "Suggestion: [alternative or 'None — proceed as planned']\n\n"
        "You are a COPILOT — the doctor makes the final call. Be concise and direct."
    ),
    tools=[validate_ada_compliance],
)
