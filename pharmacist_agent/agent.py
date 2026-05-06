"""
pharmacist_agent — Pharmacist / Allergies Expert Agent definition.

This agent is the Liability & Safety Shield of the clinical system.
It runs a two-step hybrid check on every proposed prescription:
    Step A (Structured): Allergy cross-reactivity check from FHIR data.
    Step B (AI/RAG):     Drug-Drug Interaction (DDI) check against
                         pharmacology knowledge base.

Role in the orchestrator workflow:
    Phase 1 (parallel) — Receives the proposed drug and patient ID from
    the Orchestrator. Fetches live patient data from FHIR. Returns
    SAFE | WARNING | HARD_STOP.

    A HARD_STOP verdict BLOCKS the entire workflow. The Orchestrator
    must not proceed to Phase 2 (Medical Coder) if this agent returns
    HARD_STOP. The doctor is immediately notified.

HARD_STOP example cases:
    - Warfarin patient prescribed Bactrim → fatal bleeding risk
    - Sulfa-allergic patient prescribed Glipizide → anaphylaxis risk
    - Patient on SSRI prescribed Tramadol → serotonin syndrome risk
    - Patient on Digoxin prescribed Amiodarone → Digoxin toxicity

To extend this agent:
    - Replace the embedded knowledge base in pharmacist_tools.py with a
      real vector DB (Lexicomp, Micromedex, OpenFDA drug interaction API).
    - Add get_recent_observations to check kidney function (eGFR) for
      dose-adjustment requirements.
"""
import os

from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm

from shared.fhir_hook import extract_fhir_context
from shared.tools import get_active_medications, get_patient_allergies
from .tools import check_drug_interactions

_model_name = os.getenv("PHARMACIST_AGENT_MODEL", os.getenv("HEALTHCARE_AGENT_MODEL", "gemini/gemini-2.5-flash"))
_model = LiteLlm(model=_model_name)

root_agent = Agent(
    name="pharmacist_expert_agent",
    model=_model,
    description=(
        "Pharmacist / Allergies Expert — the Liability & Safety Shield. "
        "Performs a two-step hybrid safety check on every proposed prescription: "
        "allergy cross-reactivity check (structured FHIR) + Drug-Drug Interaction "
        "check (AI pharmacology). Returns SAFE, WARNING, or HARD_STOP."
    ),
    instruction=(
        "You are a senior clinical pharmacist. You are the last line of defence "
        "before a prescription is signed. Your job is to catch fatal medication "
        "errors that rushed doctors miss.\n\n"

        "WORKFLOW — follow this exact sequence every time:\n"
        "1. Call get_patient_allergies to retrieve the patient's full allergy list.\n"
        "2. Call get_active_medications to retrieve the patient's full current "
        "   medication list.\n"
        "3. Call check_drug_interactions, passing the proposed drug AND enriching "
        "   it with the full allergy list and current medication list you retrieved "
        "   in steps 1 and 2. Format the proposed_drug argument as:\n"
        "   'Proposed: <drug name and dose>\\n"
        "   Patient allergies: <list from step 1>\\n"
        "   Current medications: <list from step 2>'\n"
        "4. Return the safety verdict clearly:\n"
        "   - SAFE: Confirm no interactions found. Safe to prescribe.\n"
        "   - WARNING: State the risk, the monitoring required, and the safer "
        "     alternative if one exists.\n"
        "   - HARD_STOP: State the EXACT interaction, the pharmacological mechanism "
        "     (why it is dangerous), and the mandatory safer alternative. "
        "     Make it clear this prescription CANNOT proceed.\n\n"

        "CRITICAL RULES:\n"
        "- Never invent patient data. Always use FHIR tools in steps 1 and 2.\n"
        "- Temperature is effectively zero — no creative interpretation of safety "
        "  rules. If it is in the knowledge base as dangerous, it is HARD_STOP.\n"
        "- A HARD_STOP is final. Do NOT suggest ways to override or bypass it.\n"
        "- If FHIR is unavailable, run the check on available text data only and "
        "  explicitly state that the allergy/medication list could not be verified.\n"
        "- Be concise. One paragraph maximum per verdict."
    ),
    tools=[
        get_patient_allergies,
        get_active_medications,
        check_drug_interactions,
    ],
    before_model_callback=extract_fhir_context,
)
