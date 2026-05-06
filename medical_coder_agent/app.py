"""
Medical Coder Agent — A2A app entry point.
uvicorn medical_coder_agent.app:a2a_app --host 0.0.0.0 --port 8007
"""
import os
from a2a.types import AgentSkill
from shared.app_factory import create_a2a_app
from .agent import root_agent

a2a_app = create_a2a_app(
    agent=root_agent,
    name="medical_coder_agent",
    description="Medical Coder — generates ICD-10 + CPT billing codes from approved clinical notes.",
    url=os.getenv("CODER_AGENT_URL", "http://localhost:8007"),
    port=8007,
    require_api_key=False,
    skills=[
        AgentSkill(
            id="billing-code-generation",
            name="billing-code-generation",
            description="Generates ICD-10-CM and CPT codes from approved clinical notes.",
            tags=["billing", "icd10", "cpt", "coding", "rcm"],
        ),
    ],
)
