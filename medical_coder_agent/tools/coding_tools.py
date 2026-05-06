"""
Medical Coder Tool — Demo Mode
Transforms approved clinical notes into ICD-10 + CPT billing codes.
Triggered ONLY after doctor clicks Approve.
"""
import json
import logging
import os

import litellm

logger = logging.getLogger(__name__)


def generate_billing_codes(approved_clinical_note: str) -> dict:
    """
    Reads the doctor-approved clinical note and generates ICD-10-CM diagnosis
    codes and CPT procedure codes for billing.

    This tool runs ONLY after the doctor has reviewed and approved the
    clinical summary from Phase 1. It uses NLP extraction to identify all
    documented diagnoses and procedures, then maps them to billing codes.

    Args:
        approved_clinical_note: The final doctor-approved clinical note or
                                 summary text after all safety checks passed.

    Returns dict with ICD-10 codes, CPT codes, and billing summary.
    """
    logger.info("generate_billing_codes called")
    model = os.getenv("CODER_AGENT_MODEL", "gemini/gemini-2.5-flash")

    system_prompt = """You are a certified medical coder (CPC) specializing in ICD-10-CM and CPT coding.
Your job: read the approved clinical note, extract all documented diagnoses and procedures,
and assign the most specific and accurate billing codes.

CODING RULES:
- Always use the most specific ICD-10 code available (highest specificity = more digits)
- Code ALL documented conditions — primary diagnosis first, then comorbidities
- CPT codes should reflect what actually happened in the encounter
- Include E/M (Evaluation & Management) CPT code based on complexity
- Do NOT code conditions that are "suspected" or "possible" — only documented

COMMON E/M CODES:
- 99213: Office visit, low complexity (established patient, 20-29 min)
- 99214: Office visit, moderate complexity (established patient, 30-39 min)
- 99215: Office visit, high complexity (established patient, 40-54 min)
- 99203: Office visit, low complexity (new patient)
- 99204: Office visit, moderate complexity (new patient)

COMMON ICD-10 DIABETES CODES:
- E11.9:  Type 2 diabetes mellitus without complications
- E11.65: Type 2 diabetes with hyperglycemia
- E11.40: Type 2 diabetes with diabetic neuropathy, unspecified
- E11.21: Type 2 diabetes with diabetic nephropathy
- E11.311: Type 2 diabetes with mild nonproliferative retinopathy
- E10.9:  Type 1 diabetes mellitus without complications
- N18.3:  Chronic kidney disease, stage 3
- I10:    Essential hypertension
- I25.10: Atherosclerotic heart disease (ASCVD)
- Z79.4:  Long-term use of insulin

=== OUTPUT FORMAT ===
Respond ONLY with valid JSON. No markdown, no preamble.
{
  "primary_diagnosis": {
    "description": "<main diagnosis>",
    "icd10_code": "<code>",
    "icd10_description": "<full official description>"
  },
  "secondary_diagnoses": [
    {
      "description": "<condition>",
      "icd10_code": "<code>",
      "icd10_description": "<full official description>"
    }
  ],
  "cpt_codes": [
    {
      "code": "<CPT code>",
      "description": "<what this covers>",
      "units": 1
    }
  ],
  "billing_summary": "<2 sentence summary for the billing team>",
  "documentation_gaps": "<any missing documentation that could cause a denial, or null>"
}"""

    try:
        response = litellm.completion(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user",   "content": f"Approved Clinical Note:\n\n{approved_clinical_note}"},
            ],
            max_tokens=700,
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
        result["agent"] = "Medical Coder"
        return result
    except Exception as e:
        logger.error("generate_billing_codes error: %s", e)
        return {"status": "error", "agent": "Medical Coder", "error_message": str(e)}
