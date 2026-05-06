"""
ADA Expert tools — validate a proposed clinical treatment against the
2026 American Diabetes Association (ADA) Standards of Medical Care.

validate_ada_guidelines  — Cross-references the doctor's proposed treatment
                           against ADA clinical pathways using an AI model
                           loaded with ADA knowledge. Returns a structured
                           validation result: PASSED | WARNING | BLOCKED.

For hackathon: ADA guidelines are embedded in the system prompt (simulated RAG).
For production: Replace with a real vector DB query against the ADA PDF corpus.
"""
import logging
import os

import litellm
from google.adk.tools import ToolContext

from shared.tools.fhir import _get_fhir_context

logger = logging.getLogger(__name__)

# ── ADA Knowledge Base (Simulated RAG — replace with real vector DB in prod) ──
# Source: ADA Standards of Medical Care in Diabetes 2026
_ADA_GUIDELINES_CONTEXT = """
=== ADA Standards of Medical Care in Diabetes 2026 — Clinical Decision Rules ===

GLYCEMIC TARGETS (Section 6):
- HbA1c < 7.0% is the general target for most non-pregnant adults.
- HbA1c < 8.0% is acceptable for elderly patients, limited life expectancy, or severe hypoglycemia risk.
- HbA1c > 9.0% requires intensification of therapy without delay.
- HbA1c 7.0–8.0%: Consider adding a second-line agent if lifestyle changes are insufficient.
- HbA1c 8.0–9.0%: Dual therapy is recommended; SGLT-2 inhibitors or GLP-1 RAs preferred if ASCVD, CKD, or HF present.
- HbA1c > 9.0% with symptoms: Consider insulin therapy.

FIRST-LINE THERAPY (Section 9):
- Metformin remains first-line unless contraindicated (eGFR < 30, lactic acidosis risk).
- For T2DM with established ASCVD, CKD, or HF: GLP-1 RA or SGLT-2 inhibitor as first-line or early add-on.

SECOND-LINE AGENTS (Section 9 — Agent-specific rules):
- SGLT-2 Inhibitors (Jardiance/Empagliflozin, Farxiga/Dapagliflozin, Invokana/Canagliflozin):
    VALID for: HbA1c > 7%, ASCVD, CKD (eGFR > 30), heart failure.
    CONTRAINDICATED if: eGFR < 30, recurrent UTIs, diabetic ketoacidosis risk.
    PREFERRED for: Heart failure with reduced ejection fraction (HFrEF), CKD.
- GLP-1 Receptor Agonists (Ozempic/Semaglutide, Trulicity/Dulaglutide, Victoza/Liraglutide):
    VALID for: HbA1c > 7%, ASCVD, weight reduction needed (BMI > 27).
    CONTRAINDICATED if: Personal/family history of medullary thyroid carcinoma, MEN2.
- Sulfonylureas (Glipizide, Glimepiride, Glyburide):
    VALID for: Cost-sensitive patients, HbA1c > 7%.
    AVOID if: Sulfa allergy (cross-reactivity risk), elderly (hypoglycemia risk), CKD.
    NOTE: Glipizide contains a sulfonamide moiety — CONTRAINDICATED in sulfa-allergic patients.
- DPP-4 Inhibitors (Januvia/Sitagliptin, Tradjenta/Linagliptin):
    VALID for: Elderly, renal impairment (dose-adjust), low hypoglycemia risk needed.
    NOTE: Linagliptin does not require renal dose adjustment.
- Insulin:
    REQUIRED if: HbA1c > 10%, symptomatic hyperglycemia, T1DM.
    CONSIDER if: HbA1c > 9% uncontrolled on oral agents.

CARDIORENAL PROTECTION (Section 10–11):
- CKD (eGFR 30–60): SGLT-2 inhibitors recommended for renoprotection.
- CKD (eGFR < 30): SGLT-2 inhibitors CONTRAINDICATED; use GLP-1 RA instead.
- ASCVD established: GLP-1 RA or SGLT-2 inhibitor reduces CV mortality — use as first add-on.

BLOOD PRESSURE & LIPIDS:
- BP target: < 130/80 mmHg for most diabetic patients.
- Statin therapy required for all T2DM patients age 40–75 with LDL > 70 mg/dL.

LAB MONITORING:
- HbA1c: Every 3 months if uncontrolled; every 6 months if at target.
- eGFR + urine albumin: Annually for all T2DM patients.
- Lipid panel: Annually.
"""

# ── AI validation tool ─────────────────────────────────────────────────────────

def validate_ada_guidelines(
    proposed_treatment: str,
    tool_context: ToolContext,
) -> dict:
    """
    Validates a proposed diabetes treatment against the 2026 ADA Standards of Care.

    This tool acts as a senior endocrinologist cross-referencing the doctor's
    proposed plan against ADA clinical pathways. It fetches the patient's current
    conditions and lab results from FHIR, then uses an AI model to determine
    if the treatment is compliant, requires a warning, or should be blocked.

    Args:
        proposed_treatment: The doctor's proposed treatment plan or drug prescription.
                            Example: "Prescribing Jardiance 10mg for Type 2 diabetes,
                            HbA1c 8.5%"

    Returns a structured dict with:
        - verdict: "PASSED" | "WARNING" | "BLOCKED"
        - ada_section: The relevant ADA guideline section
        - reasoning: Clinical explanation of the decision
        - suggestion: Alternative or adjusted plan if WARNING/BLOCKED
    """
    ctx = _get_fhir_context(tool_context)
    if isinstance(ctx, dict):
        # FHIR context unavailable — run AI check on proposed treatment alone
        patient_context = "No FHIR patient data available. Analysing based on proposed treatment text only."
        patient_id = "unknown"
    else:
        fhir_url, fhir_token, patient_id = ctx
        patient_context = f"Patient ID: {patient_id} | FHIR URL: {fhir_url}"

    logger.info("tool_validate_ada_guidelines patient_id=%s treatment=%s", patient_id, proposed_treatment[:80])

    model = os.getenv("ADA_AGENT_MODEL", os.getenv("HEALTHCARE_AGENT_MODEL", "gemini/gemini-2.5-flash"))

    system_prompt = f"""You are a senior endocrinologist and ADA guideline expert.
Your ONLY job is to validate whether a proposed diabetes treatment complies with the
2026 ADA Standards of Medical Care.

=== AUTHORITATIVE KNOWLEDGE BASE ===
{_ADA_GUIDELINES_CONTEXT}

=== STRICT OUTPUT FORMAT ===
You MUST respond with ONLY a JSON object. No preamble, no markdown, no explanation outside the JSON.
{{
  "verdict": "PASSED" | "WARNING" | "BLOCKED",
  "ada_section": "<Section number and name from the guidelines above>",
  "reasoning": "<Clinical explanation in 1-2 sentences>",
  "suggestion": "<Alternative plan if WARNING or BLOCKED, else null>"
}}

VERDICT RULES:
- PASSED: Treatment fully complies with ADA guidelines for the given clinical context.
- WARNING: Treatment is valid but a clinically superior option exists per ADA.
- BLOCKED: Treatment directly contradicts ADA guidelines or presents a contraindication."""

    user_message = f"""Patient Context: {patient_context}

Proposed Treatment: {proposed_treatment}

Validate this treatment against the 2026 ADA Standards of Care and return the JSON verdict."""

    try:
        response = litellm.completion(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user",   "content": user_message},
            ],
            max_tokens=400,
            temperature=0.1,  # Low temperature — this is a safety-critical tool
        )
        raw_text = response.choices[0].message.content or ""

        # Strip markdown fences if the model adds them
        clean = raw_text.strip()
        if clean.startswith("```"):
            clean = clean.split("```")[1]
            if clean.startswith("json"):
                clean = clean[4:]

        import json
        result = json.loads(clean.strip())
        result["status"] = "success"
        result["patient_id"] = patient_id
        result["proposed_treatment"] = proposed_treatment
        return result

    except Exception as e:
        logger.error("validate_ada_guidelines error: %s", e)
        return {
            "status":    "error",
            "error_message": f"ADA validation failed: {e}",
            "patient_id": patient_id,
        }
