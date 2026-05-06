"""
pharmacist_agent — A2A application entry point.

Start the server with:
    uvicorn pharmacist_agent.app:a2a_app --host 0.0.0.0 --port 8005

Agent card (public):
    GET http://localhost:8005/.well-known/agent-card.json

All other endpoints require X-API-Key header.
"""
import os

from a2a.types import AgentSkill
from shared.app_factory import create_a2a_app

from .agent import root_agent

a2a_app = create_a2a_app(
    agent=root_agent,
    name="pharmacist_expert_agent",
    description=(
        "Pharmacist / Allergies Expert — Liability & Safety Shield. "
        "Two-step hybrid check: (1) allergy cross-reactivity against patient FHIR "
        "data, (2) AI-powered Drug-Drug Interaction check against pharmacology "
        "knowledge. Returns SAFE, WARNING, or HARD_STOP. A HARD_STOP blocks "
        "the entire prescription workflow."
    ),
    url=os.getenv("PHARMACIST_AGENT_URL", os.getenv("BASE_URL", "http://localhost:8005")),
    port=8005,
    fhir_extension_uri=f"{os.getenv('PO_PLATFORM_BASE_URL', 'http://localhost:5139')}/schemas/a2a/v1/fhir-context",
    fhir_scopes=[
        {"name": "patient/Patient.rs",             "required": True},
        {"name": "patient/AllergyIntolerance.rs",  "required": True},  # get_patient_allergies
        {"name": "patient/MedicationRequest.rs",   "required": True},  # get_active_medications
    ],
    skills=[
        AgentSkill(
            id="allergy-safety-check",
            name="allergy-safety-check",
            description=(
                "Cross-references a proposed drug against the patient's known "
                "allergies. Detects sulfa/penicillin/NSAID cross-reactivities. "
                "Returns SAFE or HARD_STOP."
            ),
            tags=["allergy", "safety", "hard-stop", "fhir"],
        ),
        AgentSkill(
            id="drug-interaction-check",
            name="drug-interaction-check",
            description=(
                "Detects dangerous Drug-Drug Interactions (DDIs) between a "
                "proposed drug and the patient's full active medication list. "
                "Catches fatal combinations like Warfarin + Bactrim. "
                "Returns SAFE, WARNING, or HARD_STOP."
            ),
            tags=["drug-interaction", "ddi", "safety", "pharmacology", "hard-stop"],
        ),
    ],
)
