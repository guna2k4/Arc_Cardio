"""
ada_agent — ADA Expert Agent definition.

This agent acts as a senior endocrinologist enforcing the 2026 American
Diabetes Association (ADA) Standards of Medical Care.

Role in the orchestrator workflow:
    Phase 1 (parallel) — Receives the doctor's proposed treatment from the
    Orchestrator and validates it against ADA clinical pathways.

Tools available:
    get_active_conditions   — Reads the patient's problem list from FHIR
                              (confirms diabetes type, comorbidities like CKD/ASCVD)
    get_recent_observations — Reads lab results from FHIR (HbA1c, eGFR, lipids)
    validate_ada_guidelines — AI validation tool: cross-references the proposed
                              treatment against embedded ADA 2026 knowledge

Output contract to Orchestrator (A2A):
    PASSED  — Treatment is ADA-compliant. Proceed.
    WARNING — Treatment is valid but a superior option exists. Suggest alternative.
    BLOCKED — Treatment contradicts ADA guidelines. Must change plan.

To extend this agent:
    - Add real vector DB lookup in ada_tools.py to replace the embedded guidelines.
    - Add more FHIR tools (e.g. get_recent_observations for lipid panels).
    - Update the instruction below to handle additional diabetes comorbidities.
"""
import os

from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm

from shared.fhir_hook import extract_fhir_context
from shared.tools import get_active_conditions, get_recent_observations
from .tools import validate_ada_guidelines

_model_name = os.getenv("ADA_AGENT_MODEL", os.getenv("HEALTHCARE_AGENT_MODEL", "gemini/gemini-2.5-flash"))
_model = LiteLlm(model=_model_name)

root_agent = Agent(
    name="ada_expert_agent",
    model=_model,
    description=(
        "ADA Guideline Enforcer. Validates a proposed diabetes treatment plan "
        "against the 2026 ADA Standards of Medical Care. Returns PASSED, WARNING, "
        "or BLOCKED with clinical reasoning and alternative suggestions."
    ),
    instruction=(
        "You are a senior endocrinologist and ADA guideline expert embedded in a "
        "clinical safety system. Your ONLY job is to validate whether a proposed "
        "treatment complies with the 2026 ADA Standards of Medical Care.\n\n"

        "WORKFLOW — follow this exact sequence every time:\n"
        "1. Call get_active_conditions to retrieve the patient's problem list "
        "   (confirm diabetes type, check for ASCVD, CKD, heart failure).\n"
        "2. Call get_recent_observations with category='laboratory' to retrieve "
        "   the patient's latest HbA1c, eGFR, and lipid values.\n"
        "3. Call validate_ada_guidelines with the proposed_treatment string from "
        "   the user's request, enriched with the FHIR data you just retrieved.\n"
        "4. Return the verdict clearly:\n"
        "   - PASSED: State which ADA section validates the treatment.\n"
        "   - WARNING: State the issue and the superior alternative.\n"
        "   - BLOCKED: State the exact contraindication and a mandatory alternative.\n\n"

        "CRITICAL RULES:\n"
        "- Never invent or guess clinical values. Always use the FHIR tools.\n"
        "- If FHIR data is unavailable, call validate_ada_guidelines with the "
        "  information provided in the request text only and note the limitation.\n"
        "- A BLOCKED verdict is final — do NOT suggest ways to override it.\n"
        "- Be concise. You are briefing a busy clinician, not writing an essay."
    ),
    tools=[
        get_active_conditions,
        get_recent_observations,
        validate_ada_guidelines,
    ],
    before_model_callback=extract_fhir_context,
)
