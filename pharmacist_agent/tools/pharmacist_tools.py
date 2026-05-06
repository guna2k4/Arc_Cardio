"""
Pharmacist Expert Tool — Demo Mode
Two-step hybrid safety check:
  Step A: Allergy cross-reactivity check (extracted from transcript)
  Step B: Drug-Drug Interaction check (extracted from transcript)
Works entirely from clinical transcript. No FHIR or external DB needed.
"""
import json
import logging
import os

import litellm

logger = logging.getLogger(__name__)

_PHARMACOLOGY_KNOWLEDGE = """
=== Critical Drug Interactions & Allergy Cross-Reactivities ===

ANTICOAGULANTS — Warfarin:
- Warfarin + Bactrim/TMP-SMX: HARD_STOP — inhibits CYP2C9, INR spikes → fatal bleeding
- Warfarin + any antibiotic (Metronidazole, Fluconazole, Cipro): HARD_STOP — bleeding risk
- Warfarin + NSAIDs (Ibuprofen, Naproxen): HARD_STOP — additive bleeding
- Warfarin + Amiodarone: HARD_STOP — potentiates anticoagulation severely

ANTIDEPRESSANTS — Serotonin Syndrome:
- SSRI/SNRI (Sertraline, Venlafaxine, Fluoxetine) + Tramadol: HARD_STOP — serotonin syndrome
- Any SSRI + Linezolid: HARD_STOP — MAO inhibitor interaction
- Venlafaxine + Adderall/Amphetamine: WARNING — tachycardia, serotonin risk
- Two SSRIs together: HARD_STOP — serotonin syndrome

DIABETES DRUGS:
- Sulfonylurea (Glipizide, Glimepiride) + Sulfa allergy: HARD_STOP — cross-reactivity anaphylaxis
- Metformin + IV contrast (within 48h): WARNING — lactic acidosis risk
- SGLT-2 inhibitor + loop diuretics (Furosemide): WARNING — dehydration/DKA risk

CARDIAC:
- Digoxin + Amiodarone: HARD_STOP — doubles Digoxin levels → toxicity
- Beta-blockers + Verapamil/Diltiazem: HARD_STOP — severe bradycardia, heart block
- Statins (Simvastatin) + Macrolides or Azoles: HARD_STOP — rhabdomyolysis
- ACE inhibitor + Spironolactone: WARNING — hyperkalemia risk

OPIOIDS:
- Any opioid + Benzodiazepine: HARD_STOP — fatal respiratory depression (Black Box)
- Any opioid + CNS depressant: WARNING — respiratory depression

ALLERGY CROSS-REACTIVITIES:
- Sulfa allergy → Sulfonylureas (Glipizide), Thiazides, Furosemide: HARD_STOP
- Penicillin allergy → Cephalosporins: WARNING (10% cross-reactivity)
- Aspirin/NSAID allergy → All NSAIDs: HARD_STOP
"""


def analyze_medication_safety(clinical_transcript: str) -> dict:
    """
    Performs a two-step hybrid safety check on the proposed prescription.

    Step A — Allergy check: Extracts the patient's known allergies from the
    transcript and cross-references against the proposed drug for any
    cross-reactivity risk (e.g. Sulfa allergy + Glipizide = HARD_STOP).

    Step B — Drug Interaction check: Extracts the patient's full current
    medication list and checks for dangerous interactions with the proposed
    drug (e.g. Warfarin + Bactrim = HARD_STOP).

    Also reviews the patient's medical history and suggests the most
    appropriate medication based on their full clinical picture.

    Args:
        clinical_transcript: Full raw text from doctor notes or transcript.
                             Should include current meds, allergies, diagnosis.

    Returns dict with verdict (SAFE/WARNING/HARD_STOP), interaction found,
    reasoning, suggestion, and pharmacist recommendation.
    """
    logger.info("analyze_medication_safety called")
    model = os.getenv("PHARMACIST_AGENT_MODEL", "gemini/gemini-2.5-flash")

    system_prompt = f"""You are a senior clinical pharmacist — the last line of defence before a prescription is signed.
Your job: read the full clinical transcript, extract patient history, current medications,
known allergies, and proposed drug, then perform a two-step safety check.

=== PHARMACOLOGY KNOWLEDGE BASE ===
{_PHARMACOLOGY_KNOWLEDGE}

=== OUTPUT FORMAT ===
Respond ONLY with valid JSON. No markdown, no preamble.
{{
  "verdict": "SAFE" | "WARNING" | "HARD_STOP",
  "extracted_info": {{
    "patient_allergies": ["list of allergies found in transcript"],
    "current_medications": ["list of current meds found in transcript"],
    "proposed_drug": "<drug doctor wants to prescribe>",
    "relevant_history": "<any relevant medical history for drug choice>"
  }},
  "step_triggered": "allergy_check" | "drug_interaction_check" | "none",
  "interaction_found": "<specific interaction, or null if SAFE>",
  "reasoning": "<pharmacological mechanism in 2 sentences>",
  "suggestion": "<safer alternative with dose, or null if SAFE>",
  "pharmacist_recommendation": "<your own professional recommendation based on full patient history>"
}}

VERDICT RULES:
- SAFE      → no known interactions or contraindications
- WARNING   → interaction exists but manageable with monitoring
- HARD_STOP → dangerous interaction — prescription MUST be blocked

IMPORTANT: Even if verdict is SAFE, always provide a pharmacist_recommendation
based on the patient's full medical history and current medications."""

    try:
        response = litellm.completion(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user",   "content": f"Clinical Transcript:\n\n{clinical_transcript}"},
            ],
            max_tokens=600,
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
        result["agent"] = "Pharmacist Expert"

        if result.get("verdict") == "HARD_STOP":
            logger.warning("HARD_STOP triggered: %s", result.get("interaction_found"))

        return result
    except Exception as e:
        logger.error("analyze_medication_safety error: %s", e)
        return {"status": "error", "agent": "Pharmacist Expert", "error_message": str(e)}
