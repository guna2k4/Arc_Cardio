"""
ada_agent — A2A application entry point.

Start the server with:
    uvicorn ada_agent.app:a2a_app --host 0.0.0.0 --port 8004

Agent card (public):
    GET http://localhost:8004/.well-known/agent-card.json

All other endpoints require X-API-Key header.
"""
import os

from a2a.types import AgentSkill
from shared.app_factory import create_a2a_app

from .agent import root_agent

a2a_app = create_a2a_app(
    agent=root_agent,
    name="ada_expert_agent",
    description=(
        "ADA Guideline Enforcer. Validates a proposed diabetes treatment plan "
        "against the 2026 ADA Standards of Medical Care. Returns PASSED, WARNING, "
        "or BLOCKED with the relevant ADA section, clinical reasoning, and "
        "alternative suggestions where applicable."
    ),
    url=os.getenv("ADA_AGENT_URL", os.getenv("BASE_URL", "http://localhost:8004")),
    port=8004,
    fhir_extension_uri=f"{os.getenv('PO_PLATFORM_BASE_URL', 'http://localhost:5139')}/schemas/a2a/v1/fhir-context",
    fhir_scopes=[
        {"name": "patient/Patient.rs",     "required": True},
        {"name": "patient/Condition.rs",   "required": True},   # get_active_conditions
        {"name": "patient/Observation.rs", "required": True},   # get_recent_observations (HbA1c/labs)
    ],
    skills=[
        AgentSkill(
            id="ada-guideline-validation",
            name="ada-guideline-validation",
            description=(
                "Validates a proposed diabetes treatment against 2026 ADA Standards. "
                "Returns PASSED, WARNING, or BLOCKED with ADA section reference."
            ),
            tags=["ada", "diabetes", "guidelines", "safety", "fhir"],
        ),
        AgentSkill(
            id="patient-lab-review",
            name="patient-lab-review",
            description="Retrieves and interprets patient HbA1c, eGFR, and lipid lab values.",
            tags=["labs", "hba1c", "egfr", "fhir"],
        ),
    ],
)
