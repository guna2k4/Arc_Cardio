"""
Medical Coder Agent — Demo Mode
Generates ICD-10 + CPT billing codes from approved clinical note.
Triggered ONLY after doctor approves. Port: 8007
"""
import os
from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm
from .tools import generate_billing_codes

_model = LiteLlm(model=os.getenv("CODER_AGENT_MODEL", "gemini/gemini-2.5-flash"))

root_agent = Agent(
    name="medical_coder_agent",
    model=_model,
    description=(
        "Medical Coder — Automated Biller. Reads the doctor-approved clinical "
        "note and generates ICD-10-CM diagnosis codes and CPT procedure codes "
        "for billing. Runs only after doctor approval."
    ),
    instruction=(
        "You are a certified medical coder (CPC) acting as a billing copilot.\n"
        "Your job: transform the approved clinical note into billing codes so "
        "the hospital gets paid correctly and immediately.\n\n"
        "WORKFLOW:\n"
        "1. Call generate_billing_codes with the approved clinical note.\n"
        "2. Present the billing payload clearly:\n\n"
        "FORMAT your response like this:\n"
        "BILLING CODES GENERATED\n"
        "━━━━━━━━━━━━━━━━━━━━━━━\n"
        "Primary Diagnosis:\n"
        "  [ICD-10 code] — [description]\n\n"
        "Secondary Diagnoses:\n"
        "  [ICD-10 code] — [description]\n"
        "  ...\n\n"
        "Procedures (CPT):\n"
        "  [CPT code] — [description]\n\n"
        "Billing Summary: [2 sentences for billing team]\n"
        "⚠ Documentation Gaps: [any missing info that could cause denial]\n\n"
        "Be precise — wrong codes = claim denials."
    ),
    tools=[generate_billing_codes],
)
