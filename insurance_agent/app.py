"""
Insurance Expert Agent — A2A app entry point.
uvicorn insurance_agent.app:a2a_app --host 0.0.0.0 --port 8006
"""
import os
from a2a.types import AgentSkill
from shared.app_factory import create_a2a_app
from .agent import root_agent

a2a_app = create_a2a_app(
    agent=root_agent,
    name="insurance_expert_agent",
    description="Insurance Expert — checks drug coverage, tier, prior auth requirements, and suggests covered alternatives.",
    url=os.getenv("INSURANCE_AGENT_URL", "http://localhost:8006"),
    port=8006,
    require_api_key=False,
    skills=[
        AgentSkill(
            id="drug-coverage-check",
            name="drug-coverage-check",
            description="Checks if proposed drug is covered, its tier, copay, and prior auth requirements.",
            tags=["insurance", "coverage", "prior-auth", "formulary"],
        ),
    ],
)
