"""
Insurance Expert Tool — Demo Mode
Checks if the proposed drug is covered by the patient's insurance.
Uses a simulated formulary for common drugs + AI analysis.
No external PBM database needed for demo.
"""
import json
import logging
import os

import litellm

logger = logging.getLogger(__name__)

# Simulated insurance formulary — covers the most common drugs
# Tier 1 = Generic/preferred ($0-10 copay)
# Tier 2 = Preferred brand ($30-50 copay)
# Tier 3 = Non-preferred brand (requires Prior Auth or Step Therapy)
# NOT_COVERED = Not on formulary
_FORMULARY = """
=== Simulated Insurance Formulary (Medicare Part D / Commercial) ===

DIABETES — Tier 1 (Covered, low/no copay):
- Metformin (generic): COVERED, Tier 1, $0 copay
- Glipizide (generic): COVERED, Tier 1, $5 copay
- Glimepiride (generic): COVERED, Tier 1, $5 copay
- Insulin (NPH, Regular): COVERED, Tier 1, $35 cap (Medicare)
- Sitagliptin/Januvia: COVERED, Tier 2, $45 copay

DIABETES — Tier 3 (Requires Prior Authorization):
- Jardiance/Empagliflozin: COVERED, Tier 3, REQUIRES Prior Authorization
  Step therapy: Must try Metformin first (unless CKD/HF documented)
- Farxiga/Dapagliflozin: COVERED, Tier 3, REQUIRES Prior Authorization
- Ozempic/Semaglutide: COVERED, Tier 3, REQUIRES Prior Authorization
  Step therapy: Must try 2 other agents first
- Trulicity/Dulaglutide: COVERED, Tier 3, REQUIRES Prior Authorization
- Mounjaro/Tirzepatide: COVERED, Tier 3, REQUIRES Prior Authorization + obesity documentation

DIABETES — Not Covered:
- Rybelsus (oral semaglutide): NOT_COVERED on most Medicare Part D plans

ANTIBIOTICS — Tier 1:
- Amoxicillin: COVERED, Tier 1, $4 copay
- Bactrim/TMP-SMX: COVERED, Tier 1, $4 copay
- Ciprofloxacin: COVERED, Tier 1, $8 copay
- Azithromycin: COVERED, Tier 1, $10 copay

CARDIAC — Mixed Coverage:
- Lisinopril: COVERED, Tier 1, $4 copay
- Warfarin: COVERED, Tier 1, $4 copay
- Atorvastatin: COVERED, Tier 1, $10 copay
- Metoprolol: COVERED, Tier 1, $8 copay
- Amiodarone: COVERED, Tier 2, $40 copay

PRIOR AUTHORIZATION COMMON CRITERIA:
- SGLT-2 inhibitors: Require documented CKD, HF, or ASCVD for expedited PA
- GLP-1 agonists: Require A1c > 8% + trial of Metformin documented
- Brand drugs over generic: Always require PA if generic equivalent exists
"""


def check_insurance_coverage(clinical_transcript: str) -> dict:
    """
    Checks whether the proposed drug is covered by the patient's insurance.

    Extracts the proposed drug and any insurance information from the transcript,
    then checks against a simulated formulary. Uses NO RAG — this is a strict
    structured lookup to prevent financial hallucination.

    For demo: uses a simulated formulary covering the most common diabetes,
    cardiac, and antibiotic drugs.

    Args:
        clinical_transcript: Full raw text from doctor notes or transcript.

    Returns dict with coverage status, tier, prior auth requirements, copay,
    and the best covered alternative if the drug is Tier 3 or not covered.
    """
    logger.info("check_insurance_coverage called")
    model = os.getenv("INSURANCE_AGENT_MODEL", "gemini/gemini-2.5-flash")

    system_prompt = f"""You are a medical insurance specialist and Prior Authorization expert.
Your job: read the clinical transcript, identify the proposed drug and any insurance
information mentioned, then check coverage against the formulary below.

IMPORTANT: Use ONLY the formulary data below. Do NOT invent coverage details.
If a drug is not in the formulary, say NOT_FOUND — do not guess.

=== INSURANCE FORMULARY ===
{_FORMULARY}

=== OUTPUT FORMAT ===
Respond ONLY with valid JSON. No markdown, no preamble.
{{
  "coverage_status": "COVERED" | "PRIOR_AUTH_REQUIRED" | "NOT_COVERED" | "NOT_FOUND",
  "proposed_drug": "<drug extracted from transcript>",
  "tier": "Tier 1" | "Tier 2" | "Tier 3" | "Not on formulary",
  "copay": "<estimated copay or 'unknown'>",
  "prior_auth_required": true | false,
  "prior_auth_criteria": "<what documentation is needed for PA, or null>",
  "step_therapy_required": true | false,
  "step_therapy_note": "<what drugs must be tried first, or null>",
  "covered_alternative": "<Tier 1 or Tier 2 equivalent that IS covered, or null>",
  "recommendation": "<insurance expert's recommendation in 1-2 sentences>"
}}"""

    try:
        response = litellm.completion(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user",   "content": f"Clinical Transcript:\n\n{clinical_transcript}"},
            ],
            max_tokens=500,
            temperature=0.0,
        )
        raw = response.choices[0].message.content or ""
        clean = raw.strip()
        if clean.startswith("```"):
            clean = clean.split("```")[1]
            if clean.startswith("json"):
                clean = clean[4:]
        result = json.loads(clean.strip())
        result["status"] = "success"
        result["agent"] = "Insurance Expert"
        return result
    except Exception as e:
        logger.error("check_insurance_coverage error: %s", e)
        return {"status": "error", "agent": "Insurance Expert", "error_message": str(e)}
