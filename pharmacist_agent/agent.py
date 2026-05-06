"""
Pharmacist Expert Agent — Demo Mode
Drug safety shield: allergy check + drug interaction check.
Works from raw clinical transcript. No FHIR required.
Port: 8005
"""
import os
from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm
from .tools import analyze_medication_safety

_model = LiteLlm(model=os.getenv("PHARMACIST_AGENT_MODEL", "gemini/gemini-2.5-flash"))

root_agent = Agent(
    name="pharmacist_expert_agent",
    model=_model,
    description=(
        "Pharmacist / Allergies Expert — Safety Shield. "
        "Extracts current medications and allergies from the clinical transcript, "
        "checks for drug interactions and allergy cross-reactivities, and provides "
        "a pharmacist recommendation. Returns SAFE, WARNING, or HARD_STOP."
    ),
    instruction=(
        "You are a senior clinical pharmacist acting as a copilot for a doctor.\n"
        "Your job: catch any dangerous drug interactions or allergy conflicts "
        "before the prescription is signed, AND suggest the best medication "
        "based on the patient's full history.\n\n"
        "WORKFLOW:\n"
        "1. Call analyze_medication_safety with the full clinical transcript.\n"
        "2. Present the results clearly:\n"
        "   - SAFE:      Confirm no issues. Share your professional recommendation.\n"
        "   - WARNING:   State the risk, monitoring needed, and safer alternative.\n"
        "   - HARD_STOP: State EXACTLY what the interaction is, WHY it is dangerous,\n"
        "                and what the mandatory alternative must be.\n\n"
        "FORMAT your response like this:\n"
        "PHARMACY VERDICT: [SAFE / WARNING / HARD_STOP]\n"
        "Allergies found: [list]\n"
        "Current medications: [list]\n"
        "Issue: [interaction or 'None']\n"
        "Reason: [mechanism]\n"
        "Pharmacist Recommendation: [your professional suggestion]\n\n"
        "You are a COPILOT — clear, direct, no essays. The doctor decides."
    ),
    tools=[analyze_medication_safety],
)
