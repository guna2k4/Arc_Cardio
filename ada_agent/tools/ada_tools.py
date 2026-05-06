"""
ADA Expert Tool — Demo Mode
Validates a doctor's prescription against 2026 ADA Standards of Care.
Works entirely from the raw clinical transcript. No FHIR or external DB needed.
"""
import json
import logging
import os

import litellm

logger = logging.getLogger(__name__)

_ADA_RULES = """
=== ADA Standards of Medical Care 2026 — Key Rules ===

GLYCEMIC TARGETS:
- HbA1c < 7.0%  → at target, maintain current therapy
- HbA1c 7-8%    → consider adding second-line agent
- HbA1c 8-9%    → dual therapy recommended, prefer SGLT-2 or GLP-1 if CKD/ASCVD present
- HbA1c > 9%    → intensify immediately, consider insulin

FIRST LINE: Metformin (unless eGFR < 30 or lactic acidosis risk)

SECOND LINE AGENTS:
- SGLT-2 Inhibitors (Jardiance/Empagliflozin, Farxiga, Invokana):
  VALID: HbA1c > 7%, CKD (eGFR 30-60), heart failure, ASCVD
  BLOCKED: eGFR < 30, recurrent UTIs, DKA risk

- GLP-1 Agonists (Ozempic/Semaglutide, Trulicity, Victoza):
  VALID: HbA1c > 7%, ASCVD, obesity (BMI > 27)
  BLOCKED: medullary thyroid cancer history, MEN2

- Sulfonylureas (Glipizide, Glimepiride, Glyburide):
  VALID: cost-sensitive patients, HbA1c > 7%
  BLOCKED: Sulfa allergy (cross-reactivity), CKD (eGFR < 45), elderly (hypoglycemia risk)
  NOTE: Glipizide contains sulfonamide — CONTRAINDICATED in sulfa allergy

- DPP-4 Inhibitors (Januvia/Sitagliptin, Tradjenta):
  VALID: elderly, renal impairment, low hypoglycemia risk needed

- Insulin:
  REQUIRED: HbA1c > 10%, Type 1 diabetes, symptomatic hyperglycemia

CARDIORENAL:
- CKD (eGFR 30-60): SGLT-2 inhibitors preferred for kidney protection
- CKD (eGFR < 30): SGLT-2 BLOCKED — use GLP-1 instead
- Established ASCVD/Heart Failure: GLP-1 or SGLT-2 as first add-on
"""


def validate_ada_compliance(clinical_transcript: str) -> dict:
    """
    Validates the doctor's prescription plan against 2026 ADA Standards of Care.

    Reads the full clinical transcript, extracts patient diagnosis, lab values
    (HbA1c, eGFR), comorbidities, and proposed drug, then cross-references
    against ADA clinical pathways. No external database needed.

    Args:
        clinical_transcript: Full raw text from doctor notes or encounter transcript.

    Returns dict with verdict (PASSED/WARNING/BLOCKED), ADA section, reasoning, suggestion.
    """
    logger.info("validate_ada_compliance called")
    model = os.getenv("ADA_AGENT_MODEL", "gemini/gemini-2.5-flash")

    system_prompt = f"""You are a senior endocrinologist and ADA guideline expert.
Read the clinical transcript, extract diabetes-related facts, and validate
the proposed prescription against the 2026 ADA Standards of Care.

=== 2026 ADA STANDARDS ===
{_ADA_RULES}

=== OUTPUT FORMAT ===
Respond ONLY with valid JSON. No markdown, no preamble.
{{
  "verdict": "PASSED" | "WARNING" | "BLOCKED",
  "extracted_facts": {{
    "diagnosis": "<diabetes type + comorbidities found>",
    "hba1c": "<HbA1c value or not mentioned>",
    "egfr": "<eGFR or not mentioned>",
    "proposed_drug": "<drug doctor wants to prescribe>"
  }},
  "ada_section": "<relevant ADA section>",
  "reasoning": "<2 sentence clinical explanation>",
  "suggestion": "<better alternative, or null if PASSED>"
}}

VERDICT RULES:
- PASSED  → fully complies with ADA guidelines
- WARNING → valid but a superior ADA-recommended option exists
- BLOCKED → direct ADA contraindication — must change plan"""

    try:
        response = litellm.completion(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user",   "content": f"Clinical Transcript:\n\n{clinical_transcript}"},
            ],
            max_tokens=500,
            temperature=0.1,
        )
        raw = response.choices[0].message.content or ""
        clean = raw.strip()
        if clean.startswith("```"):
            clean = clean.split("```")[1]
            if clean.startswith("json"):
                clean = clean[4:]
        result = json.loads(clean.strip())
        result["status"] = "success"
        result["agent"] = "ADA Expert"
        return result
    except Exception as e:
        logger.error("validate_ada_compliance error: %s", e)
        return {"status": "error", "agent": "ADA Expert", "error_message": str(e)}
