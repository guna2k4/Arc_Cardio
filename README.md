# Arc Cardio — AI Clinical Orchestrator

A multi-agent AI system for real-time clinical decision support built on Google ADK + A2A Protocol + FHIR R4.

## Agents

| Agent | Port | Role |
|---|---|---|
| `ada_agent` | 8004 | ADA Guideline Enforcer — validates treatment against 2026 ADA Standards |
| `pharmacist_agent` | 8005 | Pharmacist Safety Shield — drug interaction + allergy HARD STOP |
| `insurance_agent` | 8006 | Insurance Expert — coverage & prior auth check *(coming soon)* |
| `medical_coder_agent` | 8007 | Medical Coder — ICD-10 / CPT billing codes *(coming soon)* |
| `orchestrator` | 8003 | Master Orchestrator — coordinates all agents |
| `healthcare_agent` | 8001 | Base FHIR agent |
| `general_agent` | 8002 | ICD-10 lookup + datetime |

## MCP Tools
See `po-community-mcp/python/` for the FHIR MCP tool layer.

## Built with
- Google ADK
- A2A Protocol v1
- FHIR R4
- LiteLLM (Gemini / Claude / GPT-4o)
