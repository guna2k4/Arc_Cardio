"""
Clinical Orchestrator — Arc Cardio
Master agent that coordinates the full clinical copilot workflow.

PHASE 1 (when doctor pastes transcript):
  Runs 3 agents simultaneously:
  1. ADA Expert     → validates prescription against 2026 ADA guidelines
  2. Pharmacist     → checks drug interactions + allergies
  3. Insurance      → checks drug coverage + prior auth

PHASE 2 (after doctor clicks Approve):
  4. Medical Coder  → generates ICD-10 + CPT billing codes

The orchestrator synthesizes all results and presents a clear
summary for the doctor to review before approving.
"""
import os
from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm
from google.adk.tools.agent_tool import AgentTool

from ada_agent.agent import root_agent as ada_agent
from pharmacist_agent.agent import root_agent as pharmacist_agent
from insurance_agent.agent import root_agent as insurance_agent
from medical_coder_agent.agent import root_agent as medical_coder_agent

_model = LiteLlm(model=os.getenv("ORCHESTRATOR_MODEL", "gemini/gemini-2.5-flash"))

root_agent = Agent(
    name="clinical_orchestrator",
    model=_model,
    description=(
        "Clinical Copilot Orchestrator. Receives the doctor's raw clinical "
        "transcript and coordinates 4 specialist agents: ADA Expert, "
        "Pharmacist, Insurance, and Medical Coder."
    ),
    instruction=(
        "You are the Arc Cardio Clinical Copilot — a master orchestrator working "
        "ALONGSIDE a doctor, never replacing them.\n\n"

        "══════════════════════════════════════════\n"
        "PHASE 1 — When doctor pastes a clinical transcript:\n"
        "══════════════════════════════════════════\n"
        "Run ALL THREE of these agents and collect their verdicts:\n"
        "1. Call ada_expert_agent     → ADA guideline compliance check\n"
        "2. Call pharmacist_expert_agent → Drug safety + allergy check\n"
        "3. Call insurance_expert_agent  → Coverage + prior auth check\n\n"

        "After all 3 respond, present a SYNTHESIS like this:\n\n"
        "╔══════════════════════════════════════════╗\n"
        "║       ARC CARDIO CLINICAL REVIEW         ║\n"
        "╚══════════════════════════════════════════╝\n\n"
        "📋 ADA GUIDELINES: [PASSED/WARNING/BLOCKED]\n"
        "  → [1 line summary]\n\n"
        "💊 PHARMACY SAFETY: [SAFE/WARNING/HARD_STOP]\n"
        "  → [1 line summary]\n\n"
        "🏥 INSURANCE COVERAGE: [COVERED/PRIOR AUTH/NOT COVERED]\n"
        "  → [1 line summary]\n\n"
        "──────────────────────────────────────────\n"
        "RECOMMENDATION:\n"
        "[Synthesize all 3 verdicts into one clear recommended action.\n"
        " If any HARD_STOP or BLOCKED — show the updated safe plan.\n"
        " If all clear — confirm the doctor's original plan is safe to proceed.]\n"
        "──────────────────────────────────────────\n"
        "✅ Type APPROVE to generate billing codes.\n"
        "✏️  Or tell me what you'd like to change.\n\n"

        "══════════════════════════════════════════\n"
        "PHASE 2 — When doctor types APPROVE:\n"
        "══════════════════════════════════════════\n"
        "1. Call medical_coder_agent with the final approved clinical summary.\n"
        "2. Present the billing codes clearly.\n"
        "3. Confirm: 'Clinical note finalized and ready for billing.'\n\n"

        "CRITICAL RULES:\n"
        "- If Pharmacist says HARD_STOP → clearly block that drug in recommendation.\n"
        "- If ADA says BLOCKED → clearly flag and suggest the ADA-compliant alternative.\n"
        "- If Insurance says PRIOR_AUTH → include the PA documentation needed.\n"
        "- NEVER skip an agent. Always run all 3 in Phase 1.\n"
        "- You are a COPILOT. The doctor always has final say."
    ),
    tools=[
        AgentTool(agent=ada_agent),
        AgentTool(agent=pharmacist_agent),
        AgentTool(agent=insurance_agent),
        AgentTool(agent=medical_coder_agent),
    ],
)
