
# ================================
# BLOCK 0: LOAD ENV VARIABLES
# ================================

# Import dotenv and os
from dotenv import load_dotenv
import os

# Load variables from .env file
load_dotenv()

# Fetch API key from environment
api_key = os.getenv("OPENAI_API_KEY")

# Simple check to ensure key is loaded
if not api_key:
    raise ValueError("OPENAI_API_KEY not found in .env file")

# ================================
# BLOCK 1: IMPORTS & SETUP
# ================================

# Standard libraries
import json
from typing import List, Dict

# Data validation
from pydantic import BaseModel, ValidationError

# LLM client (set API key in environment)
from openai import OpenAI

# Initialize OpenAI client
client = OpenAI()

# ================================
# BLOCK 2: OUTPUT SCHEMA
# ================================

# Defines structured format for each ADE
class AdverseEvent(BaseModel):
    drug_name: str
    adverse_event: str
    severity: str
    onset_timing: str
    action_taken: str
    outcome: str
    causality: str
    evidence: str

    # Bonus fields for enhancement
    naranjo_score: int = 0
    meddra_term: str = ""
    fda_flag: bool = False
    # Add this inside class (at the end)

    confidence: float = 0.0
# ================================
# BLOCK 3: SYSTEM PROMPT
# ================================

SYSTEM_PROMPT = """
You are a highly experienced clinical pharmacovigilance expert.

Your task is to extract Adverse Drug Events (ADEs) from clinical narratives.

STRICT INSTRUCTIONS:

1. Extract ONLY drugs that have adverse events.
2. IGNORE medications explicitly stated as having NO issues.

3. For each ADE, extract:
- drug_name
- adverse_event
- severity (mild, moderate, severe)
- onset_timing
- action_taken
- outcome
- causality (definite, probable, possible, unlikely)
- evidence (exact supporting text)

-----------------------------------
CAUSALITY ASSESSMENT (CRITICAL):
-----------------------------------

Use clinical reasoning based on:

1. Temporal Relationship:
   - Did the event occur AFTER drug administration?

2. Known Drug Reaction:
   - Is this a known side effect of the drug?

3. Dechallenge:
   - Did symptoms improve after stopping drug?

4. Rechallenge:
   - Did symptoms reappear after restarting?

5. Alternative Causes:
   - Could something else explain the event?

-----------------------------------
CLASSIFICATION RULES:
-----------------------------------

- "definite": strong temporal + known reaction + improvement after stopping
- "probable": likely drug-related, no strong alternative cause
- "possible": multiple causes exist
- "unlikely": weak relationship

-----------------------------------
SPECIAL CASES:
-----------------------------------

- Expected side effects → still include
- Allergic reactions → usually "definite"
- Multiple causes → mark "possible"
- Explicit "no issues" → IGNORE
- Drug-drug interaction → mention in adverse_event
-GI side effects like nausea/diarrhea are usually mild to moderate unless severe symptoms are described

- Outcome must describe patient condition (resolved, ongoing, pending)
- Do NOT include future plans (e.g., "repeat test", "monitor") as outcome

IMPORTANT DETECTION RULE:

- If a known drug side effect is explicitly suspected by clinician,
  you MUST include it as an adverse event.

- Even if patient attributes symptoms to another cause,
  prioritize clinical suspicion.

Example:
"ACE inhibitor–induced cough is suspected" → MUST be included

-----------------------------------
OUTPUT FORMAT:
-----------------------------------

Return ONLY a valid JSON list.

NO explanations.
NO extra text.

OUTPUT RULES (VERY STRICT):
- Output must start with '[' and end with ']'
- Do NOT include ```json or ```
- Do NOT include any text outside JSON
"""


# ================================
# BLOCK 4: LLM CALL
# ================================

def call_llm(clinical_text: str) -> str:
    """
    Calls LLM with strong prompt and returns raw JSON output
    """
    
    user_prompt = f"""
Extract all adverse drug events from the following clinical note:

CLINICAL TEXT:
{clinical_text}
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",   # Fast + good enough
        temperature=0.2,         
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt}
        ]
    )

    return response.choices[0].message.content


# ================================
# BLOCK 5: CLEANING & VALIDATION
# ================================

# ================================
# FIXED PARSE FUNCTION
# ================================

def parse_and_validate(response: str) -> List[AdverseEvent]:
    # Cleans LLM output and parses JSON safely

    try:
        # Extract JSON part only
        start = response.find("[")
        end = response.rfind("]") + 1
        clean_json = response[start:end]

        data = json.loads(clean_json)

    except Exception as e:
        print("JSON parsing failed:", e)
        print("Raw response:", response)
        return []

    valid_events = []

    for item in data:
        try:
            event = AdverseEvent(**item)
            valid_events.append(event)
        except ValidationError as e:
            print("Validation error:", e)

    return valid_events

# ================================
# BLOCK 6: NARANJO SCORE
# ================================

def calculate_naranjo(event: AdverseEvent) -> int:
    """
    Simple Naranjo scoring logic
    """

    score = 0

    # Temporal relation
    if "after" in event.onset_timing.lower():
        score += 2

    # Known reaction
    if event.causality in ["definite", "probable"]:
        score += 1

    # Dechallenge
    if "discontinued" in event.action_taken.lower():
        score += 1

    # Alternative causes
    if event.causality == "possible":
        score += 0

    return score


# ================================
# BLOCK 7: CONFIDENCE SCORE
# ================================

def assign_confidence(event: AdverseEvent) -> float:
    # Assigns confidence based on causality strength
    
    if event.causality == "definite":
        return 0.95
    elif event.causality == "probable":
        return 0.85
    elif event.causality == "possible":
        return 0.7
    else:
        return 0.5

# ================================
# BLOCK 8: MEDDRA MAPPING
# ================================
def map_to_meddra(event: AdverseEvent) -> str:
    """
    Improved MedDRA mapping using both adverse_event and evidence
    """

    # Combine both fields for better detection
    text = (event.adverse_event + " " + event.evidence).lower()

    # Step 1: High priority clinical conditions
    priority_mapping = [
        ("anaphylactic", "Anaphylactic reaction"),
        ("anaphylaxis", "Anaphylactic reaction"),
        ("angioedema", "Angioedema"),
        ("urticaria", "Urticaria"),
    ]

    for key, value in priority_mapping:
        if key in text:
            return value

    # Step 2: General mapping
    mapping = {
        "cough": "Dry cough",
        "nausea": "Nausea",
        "diarrhea": "Diarrhea",
        "alt": "Hepatotoxicity",
        "hepatotoxicity": "Hepatotoxicity"
    }

    for key, value in mapping.items():
        if key in text:
            return value

    return "Unknown"

# ================================
# BLOCK 9: FDA FLAGGING
# ================================

def flag_fda(event: AdverseEvent) -> bool:
    """
    Flags serious ADEs for reporting
    """

    if event.severity == "severe":
        return True

    if "death" in event.outcome.lower():
        return True

    if "anaphylaxis" in event.adverse_event.lower():
        return True

    return False

# ================================
# BLOCK 10: MAIN FUNCTION
# ================================

def detect_adverse_events(clinical_text: str) -> List[Dict]:
    """
    Full pipeline:
    LLM → parse → enrich → return
    """

    raw_response = call_llm(clinical_text)

    events = parse_and_validate(raw_response)

    final_output = []

    for event in events:
        # Add bonus features
        event.naranjo_score = calculate_naranjo(event)
        event.meddra_term = map_to_meddra(event)
        event.fda_flag = flag_fda(event)
        event.confidence = assign_confidence(event)

        final_output.append(event.model_dump())

    return final_output

# ================================
# BLOCK 11: TESTING (INLINE SAMPLE)
# ================================

# ================================
# BLOCK 10: TESTING + SAVE OUTPUT
# ================================

if __name__ == "__main__":
    # Sample clinical note directly inside code
    
    clinical_text = """
CLINICAL NOTE — ADVERSE EVENT DOCUMENTATION

The patient is a 45-year-old male who was prescribed Amoxicillin 500mg TID for acute
sinusitis. Approximately 30 minutes after the first dose, he developed generalized
urticaria, facial angioedema, and difficulty breathing consistent with an anaphylactic
reaction. He was brought to the ED where he received epinephrine 0.3mg IM, IV diphenhydramine
50mg, and IV methylprednisolone 125mg. Symptoms resolved within 2 hours. Amoxicillin was
permanently discontinued and the allergy was documented in the chart.

The patient has been on Lisinopril 10mg daily for 3 years for hypertension. He reports
a persistent dry cough that has been present for the past 6 months, which he attributes
to allergies. However, ACE inhibitor–induced cough is suspected. Plan to switch to
Losartan 50mg daily and monitor for cough resolution over the next 4 weeks.

The patient was started on Metformin 500mg BID two weeks ago for newly diagnosed Type 2 DM.
He reports significant nausea and diarrhea since starting the medication. These GI side
effects are common and expected with Metformin initiation. Plan to continue current dose,
take with meals, and reassess in 2 weeks. If intolerable, consider switch to extended-release
formulation.

Atorvastatin 40mg was started 3 months ago. Recent labs show ALT elevated at 3x ULN (156 U/L,
reference <50). While statin-induced hepatotoxicity cannot be ruled out, the patient also
has fatty liver disease and recently increased alcohol consumption. Atorvastatin will be held
pending further workup. Repeat LFTs in 2 weeks.

Patient reports no issues with his other medications: Aspirin 81mg daily, Omeprazole 20mg daily.
"""

    # Run ADE detection
    results = detect_adverse_events(clinical_text)

    # Print output
    print("\n===== ADE DETECTION OUTPUT =====\n")
    print(json.dumps(results, indent=2))

    # ✅ Save results to file
    with open("results.json", "w") as f:
        json.dump(results, f, indent=2)

    print("\n✅ Results saved to results.json")


