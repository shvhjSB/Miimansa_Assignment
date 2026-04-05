# Problem 07: Adverse Drug Event Detection from Clinical Narratives

## Company Context

You are an NLP engineer at a Clinical AI company. Detecting adverse drug events (ADEs) from clinical narratives is crucial for pharmacovigilance, patient safety, and regulatory reporting. ADEs are often documented in free text and require understanding the causal relationship between drugs and symptoms.

## Problem Statement

**Design and implement a Python solution that identifies adverse drug events from clinical text using an LLM, including the drug, the adverse event, the severity, and the causality assessment.**

## Fields to Extract

| Field | Description | Example |
|---|---|---|
| `drug_name` | Medication causing or suspected of causing the event | "Amoxicillin" |
| `adverse_event` | The adverse reaction/event | "anaphylactic reaction" |
| `severity` | Severity classification | "severe", "moderate", "mild" |
| `onset_timing` | When the event occurred relative to drug administration | "within 30 minutes of first dose" |
| `action_taken` | Clinical response to the event | "drug discontinued", "dose reduced" |
| `outcome` | Patient outcome | "resolved", "ongoing", "fatal" |
| `causality` | Likelihood that the drug caused the event | "definite", "probable", "possible", "unlikely" |
| `evidence` | Supporting text from the note | "developed urticaria after..." |

## Sample Input

```text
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
```

## Expected Output (JSON)

```json
[
  {
    "drug_name": "Amoxicillin",
    "adverse_event": "anaphylactic reaction (urticaria, angioedema, difficulty breathing)",
    "severity": "severe",
    "onset_timing": "within 30 minutes of first dose",
    "action_taken": "permanently discontinued; treated with epinephrine, diphenhydramine, methylprednisolone",
    "outcome": "resolved within 2 hours",
    "causality": "definite",
    "evidence": "Approximately 30 minutes after the first dose, he developed generalized urticaria, facial angioedema, and difficulty breathing"
  },
  {
    "drug_name": "Lisinopril",
    "adverse_event": "persistent dry cough",
    "severity": "mild",
    "onset_timing": "onset unclear, present for 6 months (on drug for 3 years)",
    "action_taken": "switching to Losartan",
    "outcome": "ongoing, pending drug switch",
    "causality": "probable",
    "evidence": "ACE inhibitor–induced cough is suspected"
  },
  {
    "drug_name": "Metformin",
    "adverse_event": "nausea and diarrhea",
    "severity": "mild to moderate",
    "onset_timing": "since starting medication (2 weeks ago)",
    "action_taken": "continue current dose, take with meals, reassess in 2 weeks",
    "outcome": "ongoing",
    "causality": "definite",
    "evidence": "These GI side effects are common and expected with Metformin initiation"
  },
  {
    "drug_name": "Atorvastatin",
    "adverse_event": "elevated ALT (hepatotoxicity)",
    "severity": "moderate",
    "onset_timing": "discovered at 3-month follow-up",
    "action_taken": "held pending further workup",
    "outcome": "pending further evaluation",
    "causality": "possible",
    "evidence": "statin-induced hepatotoxicity cannot be ruled out, the patient also has fatty liver disease and recently increased alcohol consumption"
  }
]
```

## Requirements

1. **Use an LLM** to identify ADEs and assess causality.
2. **Write a Python function** `detect_adverse_events(clinical_text: str) -> list[dict]` that:
   - Identifies all drug-adverse event pairs.
   - Assesses causality using the Naranjo scale criteria or WHO-UMC system.
   - Differentiates between expected side effects, allergic reactions, and idiosyncratic reactions.
   - Correctly handles cases where no adverse event is present for a medication.
3. **Prompt engineering**: Guide the LLM on causality assessment criteria:
   - Temporal relationship (did the event follow drug administration?)
   - Known drug reaction (is this a recognized side effect?)
   - Dechallenge (did the event resolve when the drug was stopped?)
   - Rechallenge (did the event recur when restarted?)
   - Alternative explanations
4. **Handle edge cases**:
   - Multiple potential causes for an event.
   - Medications explicitly stated as not causing problems.
   - Drug-drug interactions as the cause.

## Constraints

- Time limit: **30 minutes**
- Focus on causality reasoning quality and clinical accuracy.

## Evaluation Criteria

| Criteria | Weight |
|---|---|
| Correct ADE identification | 25% |
| Causality assessment quality | 30% |
| Severity and outcome classification | 15% |
| Prompt design with causality criteria | 20% |
| Code quality and edge case handling | 10% |

## Bonus Points

- Implement Naranjo score calculation from the extracted information.
- Map adverse events to MedDRA preferred terms.
- Flag ADEs that require FDA MedWatch reporting.
- Support for drug-drug interaction detection.
