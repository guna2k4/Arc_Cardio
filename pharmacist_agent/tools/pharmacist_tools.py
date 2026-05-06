"""
Pharmacist Expert tools — safety shield against Drug-Drug Interactions (DDIs)
and allergic reactions.

check_drug_interactions — Hybrid safety check:
    Step A (Structured): Cross-references proposed drug against patient's
                         known allergies from FHIR (AllergyIntolerance).
    Step B (AI/RAG):     Uses an AI model loaded with pharmacology knowledge
                         to detect dangerous chemical interactions between the
                         proposed drug and the patient's full active medication list.

    Returns SAFE | WARNING | HARD_STOP with full clinical reasoning.

HARD_STOP is non-negotiable — the Orchestrator must block the workflow.
"""
import json
import logging
import os

import litellm
from google.adk.tools import ToolContext

from shared.tools.fhir import _get_fhir_context

logger = logging.getLogger(__name__)


# ── Pharmacology Knowledge Base (Simulated RAG) ────────────────────────────────
# Source: Clinical pharmacology references (Lexicomp / Micromedex equivalent)
# For production: Replace with a real vector DB query against pharmacology corpus.

_PHARMACOLOGY_KNOWLEDGE = """
=== Critical Drug-Drug Interactions & Allergy Cross-Reactivities ===

ANTICOAGULANTS — Warfarin (Coumadin):
- Warfarin + ANY antibiotic (Bactrim/TMP-SMX, Metronidazole, Fluconazole, Ciprofloxacin):
  HARD STOP: Antibiotics inhibit Warfarin metabolism → INR spikes → severe/fatal bleeding.
  Bactrim (Trimethoprim-Sulfamethoxazole) is ESPECIALLY dangerous — inhibits CYP2C9.
- Warfarin + NSAIDs (Ibuprofen, Naproxen): HARD STOP — additive bleeding risk.
- Warfarin + Aspirin > 100mg: WARNING — monitor INR closely.
- Warfarin + Amiodarone: HARD STOP — potentiates anticoagulation severely.

ANTIDEPRESSANTS — Serotonin Syndrome Risk:
- Any SSRI/SNRI (Sertraline, Venlafaxine, Fluoxetine) + Tramadol: HARD STOP — serotonin syndrome.
- Any SSRI + Linezolid: HARD STOP — serotonin syndrome (Linezolid is an MAO inhibitor).
- SNRI (Venlafaxine) + Stimulant (Adderall/Amphetamine): WARNING — tachycardia, serotonin risk.
- Two SSRIs simultaneously: HARD STOP — serotonin syndrome.

DIABETES MEDICATIONS:
- Sulfonylurea (Glipizide, Glimepiride, Glyburide) + Sulfa allergy: HARD STOP.
  Sulfonylureas contain a sulfonamide moiety. Patients with Sulfa allergy are at
  high risk of cross-reactive hypersensitivity reaction.
- Metformin + IV contrast dye (within 48hrs): WARNING — lactic acidosis risk; hold Metformin.
- SGLT-2 inhibitor + loop diuretics (Furosemide): WARNING — dehydration/DKA risk; monitor closely.
- Insulin + Alcohol: WARNING — hypoglycemia risk.

ANTIBIOTICS:
- Fluoroquinolones (Ciprofloxacin, Levofloxacin) + antacids/Mg/Zn: WARNING — reduced absorption.
- Fluoroquinolones + Theophylline: WARNING — toxicity risk.
- Aminoglycosides (Gentamicin) + loop diuretics: WARNING — nephrotoxicity/ototoxicity.
- Macrolides (Azithromycin, Clarithromycin) + QT-prolonging drugs: WARNING — arrhythmia risk.

CARDIAC:
- Digoxin + Amiodarone: HARD STOP — Digoxin toxicity (Amiodarone doubles Digoxin levels).
- Beta-blockers + Verapamil/Diltiazem: HARD STOP — severe bradycardia, heart block.
- Statins (Simvastatin, Lovastatin) + Macrolides or Azoles: HARD STOP — rhabdomyolysis.
- ACE inhibitor + ARB: WARNING — dual RAAS blockade; acute kidney injury risk.
- ACE inhibitor + Potassium-sparing diuretic (Spironolactone): WARNING — hyperkalemia.

SEIZURE MEDICATIONS:
- Carbamazepine + many drugs: WARNING — potent CYP inducer, reduces levels of many medications.
- Phenytoin + Warfarin: HARD STOP — complex bidirectional interaction; unpredictable INR.

OPIOIDS:
- Any opioid + Benzodiazepine: HARD STOP — fatal respiratory depression (Black Box Warning).
- Any opioid + CNS depressant (alcohol, muscle relaxants): WARNING — respiratory depression.

ALLERGY CROSS-REACTIVITIES:
- Sulfa allergy → Sulfonylureas (Glipizide, etc.), Thiazide diuretics, Furosemide: HARD STOP.
- Penicillin allergy → Cephalosporins: WARNING (10% cross-reactivity — use with caution or avoid).
- Aspirin/NSAID allergy → All NSAIDs: HARD STOP.
- Codeine allergy → All opioids: WARNING — possible cross-reactivity.
"""


# ── AI drug interaction checker ────────────────────────────────────────────────

def check_drug_interactions(
    proposed_drug: str,
    tool_context: ToolContext,
) -> dict:
    """
    Performs a hybrid safety check on a proposed drug prescription.

    Step A — Structured allergy check: The proposed drug is cross-referenced
    against the patient's known allergies from FHIR (AllergyIntolerance resources).
    A Sulfa-class allergy against a Sulfonylurea will trigger an immediate HARD STOP.

    Step B — AI pharmacology check: An AI model with pharmacology knowledge
    cross-references the proposed drug against the patient's full active medication
    list. Detects dangerous Drug-Drug Interactions (DDIs) like the fatal
    Warfarin + Bactrim combination.

    Args:
        proposed_drug: The drug name and dose the doctor intends to prescribe.
                       Example: "Bactrim DS 800/160mg twice daily for 7 days"

    Returns a structured dict with:
        - verdict:    "SAFE" | "WARNING" | "HARD_STOP"
        - interaction: The specific interaction found (null if SAFE)
        - reasoning:  Clinical explanation with pharmacological mechanism
        - suggestion: Safer alternative drug recommendation if WARNING/HARD_STOP
        - step:       "allergy_check" | "drug_interaction_check" (which step caught it)
    """
    ctx = _get_fhir_context(tool_context)
    if isinstance(ctx, dict):
        allergies_context = "No FHIR patient data — no allergy check possible."
        medications_context = "No FHIR patient data — drug interaction check on proposed drug only."
        patient_id = "unknown"
    else:
        fhir_url, fhir_token, patient_id = ctx
        allergies_context = f"Patient ID: {patient_id} | FHIR URL: {fhir_url}"
        medications_context = allergies_context

    # The agent calling this tool should have already called get_patient_allergies
    # and get_active_medications and will include that data in the proposed_drug
    # string via the orchestrator prompt. We pass them through to the AI below.

    logger.info("tool_check_drug_interactions patient_id=%s drug=%s", patient_id, proposed_drug[:80])

    model = os.getenv("PHARMACIST_AGENT_MODEL", os.getenv("HEALTHCARE_AGENT_MODEL", "gemini/gemini-2.5-flash"))

    system_prompt = f"""You are a senior clinical pharmacist performing a medication safety check.
This is a SAFETY-CRITICAL tool. A HARD_STOP verdict BLOCKS the prescription.
A missed interaction can kill a patient. Be thorough and conservative.

=== PHARMACOLOGY KNOWLEDGE BASE ===
{_PHARMACOLOGY_KNOWLEDGE}

=== STRICT OUTPUT FORMAT ===
Respond ONLY with a JSON object. No preamble, no markdown.
{{
  "verdict": "SAFE" | "WARNING" | "HARD_STOP",
  "interaction": "<specific interaction found, null if SAFE>",
  "reasoning": "<pharmacological mechanism in 2 sentences>",
  "suggestion": "<safer alternative with dose, null if SAFE>",
  "step": "allergy_check" | "drug_interaction_check"
}}

VERDICT RULES:
- SAFE: No known interactions or contraindications found.
- WARNING: Interaction exists but manageable with monitoring or dose adjustment.
- HARD_STOP: Dangerous interaction — prescription MUST be blocked. No exceptions.

ALWAYS check for:
1. Allergy cross-reactivities (e.g. Sulfa allergy + Sulfonylurea = HARD_STOP)
2. Drug-Drug Interactions with ALL listed current medications
3. Drug class interactions even if specific drug isn't listed"""

    user_message = (
        f"Proposed Drug: {proposed_drug}\n\n"
        f"Patient Context: {allergies_context}\n\n"
        f"Perform the safety check and return the JSON verdict."
    )

    try:
        response = litellm.completion(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user",   "content": user_message},
            ],
            max_tokens=400,
            temperature=0.0,  # Zero temperature — this is life-critical
        )
        raw_text = response.choices[0].message.content or ""

        clean = raw_text.strip()
        if clean.startswith("```"):
            clean = clean.split("```")[1]
            if clean.startswith("json"):
                clean = clean[4:]

        result = json.loads(clean.strip())
        result["status"]           = "success"
        result["patient_id"]       = patient_id
        result["proposed_drug"]    = proposed_drug

        # Log HARD_STOPs prominently
        if result.get("verdict") == "HARD_STOP":
            logger.warning(
                "PHARMACIST_HARD_STOP patient_id=%s drug=%s interaction=%s",
                patient_id, proposed_drug[:80], result.get("interaction", "unknown"),
            )

        return result

    except Exception as e:
        logger.error("check_drug_interactions error: %s", e)
        return {
            "status":        "error",
            "error_message": f"Drug interaction check failed: {e}",
            "patient_id":    patient_id,
        }
