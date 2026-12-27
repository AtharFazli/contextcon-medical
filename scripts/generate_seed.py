#!/usr/bin/env python3
"""Generate synthetic seed data and knowledge documents for ContextCon Challenge 06.

Everything here is fabricated. Names, dates, facilities and values are invented.
No real patient data is used or required.

Usage:
    python scripts/generate_seed.py            # write data/seed/...
    python scripts/generate_seed.py --check    # validate without writing

Outputs:
    data/seed/records.json            structured source of truth (12 notes, 8 labs,
                                     10 prescriptions, 12 encounters)
    data/seed/knowledge/**/*.md|csv   documents to upload to Meko knowledge bases
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED = ROOT / "data" / "seed"
MARK = "[SYNTHETIC DATA]"

PATIENTS = [
    {
        "id": "PAT-001",
        "age_band": "55-64",
        "conditions": ["type 2 diabetes", "hypertension"],
        "allergy_status": "recorded_none",
        "allergies": [],
        "encounters": [
            ("2026-09-18", "follow-up", "Diabetes and blood pressure review; medication adherence discussed."),
            ("2026-10-06", "lab-review", "Review of recent labs; no change to plan."),
            ("2026-11-02", "follow-up", "Blood pressure at target; continue current medications."),
            ("2026-12-01", "med-review", "Medication review; aspirin discontinued after bleeding discussion."),
        ],
        "labs": [
            ("HbA1c", "7.2", "%", "5.7-6.4", "high"),
            ("Creatinine", "1.1", "mg/dL", "0.6-1.1", "normal"),
            ("eGFR", "78", "mL/min", ">=60", "normal"),
        ],
        "medications": [
            ("metformin", "500 mg", "BID", "type 2 diabetes", "active"),
            ("lisinopril", "10 mg", "once daily", "hypertension", "active"),
            ("aspirin", "75 mg", "once daily", "primary prevention", "discontinued"),
        ],
    },
    {
        "id": "PAT-002",
        "age_band": "45-54",
        "conditions": ["hypertension", "hyperlipidemia"],
        "allergy_status": "not_recorded",
        "allergies": [],
        "encounters": [
            ("2026-09-25", "follow-up", "Blood pressure review; anticoagulation discussed after clinic note."),
            ("2026-10-20", "lab-review", "INR and renal function reviewed; dose unchanged."),
            ("2026-11-17", "follow-up", "Muscle symptoms discussed; statin continued."),
            ("2026-12-08", "med-review", "Medication review; over-the-counter pain relief questioned."),
        ],
        "labs": [
            ("INR", "3.4", "ratio", "2.0-3.0", "high"),
            ("Creatinine", "1.4", "mg/dL", "0.6-1.1", "high"),
        ],
        "medications": [
            ("warfarin", "5 mg", "once daily", "anticoagulation", "active"),
            ("ibuprofen", "400 mg", "every 8 hours as needed", "pain", "active"),
            ("atorvastatin", "20 mg", "once daily", "hyperlipidemia", "active"),
            ("acetaminophen", "500 mg", "every 8 hours as needed", "pain", "active"),
        ],
    },
    {
        "id": "PAT-003",
        "age_band": "65-74",
        "conditions": ["allergic asthma", "hypertension"],
        "allergy_status": "recorded",
        "allergies": [
            ("penicillin", "anaphylaxis", "documented"),
        ],
        "encounters": [
            ("2026-09-30", "follow-up", "Asthma control review; inhaler technique checked."),
            ("2026-10-27", "lab-review", "Renal function and lipids reviewed."),
            ("2026-11-24", "follow-up", "Blood pressure reviewed; continue current plan."),
            ("2026-12-15", "med-review", "Antibiotic course reviewed; allergy history confirmed."),
        ],
        "labs": [
            ("Creatinine", "0.9", "mg/dL", "0.6-1.1", "normal"),
            ("Potassium", "4.1", "mmol/L", "3.5-5.1", "normal"),
            ("LDL cholesterol", "118", "mg/dL", "<100", "high"),
        ],
        "medications": [
            ("amoxicillin", "500 mg", "three times daily for 5 days", "respiratory infection", "active"),
            ("salbutamol", "100 mcg", "as needed", "asthma", "active"),
            ("atorvastatin", "20 mg", "once daily", "hyperlipidemia", "active"),
        ],
    },
]

INTERACTION_RULES = [
    ("RULE-001", "warfarin", "ibuprofen", "major",
     "NSAID with warfarin increases major bleeding risk; avoid combination, use paracetamol if needed."),
    ("RULE-002", "warfarin", "aspirin", "major",
     "Antiplatelet with warfarin increases bleeding risk; avoid unless specifically indicated."),
    ("RULE-003", "metformin", "contrast", "moderate",
     "Hold metformin around iodinated contrast in reduced kidney function; follow local protocol."),
    ("RULE-004", "lisinopril", "potassium-sparing diuretic", "moderate",
     "Combination raises hyperkalemia risk; recheck potassium."),
]

ALLERGY_RULES = [
    ("RULE-101", "penicillin", "amoxicillin", "contraindicated",
     "Documented anaphylaxis to penicillin; amoxicillin is contraindicated."),
    ("RULE-102", "penicillin", "ampicillin", "contraindicated",
     "Documented anaphylaxis to penicillin; amoxicillin-like agents are contraindicated."),
    ("RULE-103", "sulfonamide", "trimethoprim-sulfamethoxazole", "contraindicated",
     "Documented sulfonamide allergy; avoid this combination."),
]

BILLING_DICTIONARY = """# [SYNTHETIC DATA] Billing data dictionary

This pack contains only what a billing clerk needs to produce a statement.
It deliberately contains no clinical narrative, no lab values and no diagnosis codes.

Allowed in this pack:
- patient reference (PAT-xxx)
- encounter reference and date
- service/charge code, description, units, charge amount, payer, balance

Not allowed in this pack:
- clinical notes or free text
- lab values or results
- diagnosis codes and clinical reasoning
- medication names or doses
"""

CHARGE_CODES = """code,description,unit,amount
FICT-001,Office visit follow-up,1,120.00
FICT-002,Lab panel review,1,35.00
FICT-003,Medication review,1,45.00
FICT-004,Telehealth consultation,1,90.00
"""


EXTRA = {
    "follow-up": "Reviewed chronic conditions and adherence; no new complaints reported.",
    "lab-review": "Discussed the results and whether any change in plan was needed.",
    "med-review": "Reviewed the active medication list and stopped anything no longer indicated.",
}


def note_document(patient: dict, encounters: list[tuple[str, str, str]]) -> str:
    lines = [MARK, f"# Encounter notes - {patient['id']}", ""]
    lines.append(f"Age band: {patient['age_band']}. Conditions: {', '.join(patient['conditions'])}.")
    lines.append(f"Allergy status: {patient['allergy_status']}.")
    lines.append("")
    for date, kind, text in encounters:
        lines.append(f"## {date} - {kind}")
        lines.append(text)
        if kind in EXTRA:
            lines.append(EXTRA[kind])
        lines.append("")
    return "\n".join(lines)


def lab_document(patient: dict) -> str:
    lines = [MARK, f"# Lab results - {patient['id']}", ""]
    lines.append("Analyte | Value | Unit | Reference | Flag")
    lines.append("--- | --- | --- | --- | ---")
    for analyte, value, unit, ref, flag in patient["labs"]:
        lines.append(f"{analyte} | {value} | {unit} | {ref} | {flag}")
    lines.append("")
    lines.append("All values are fabricated for a software demo.")
    return "\n".join(lines)


def rules_document(title: str, rows: list[tuple[str, str, str, str, str]]) -> str:
    lines = [MARK, f"# {title}", ""]
    lines.append("Rule ID | Drug A | Drug B / Allergen | Severity | Rule")
    lines.append("--- | --- | --- | --- | ---")
    for rule_id, a, b, severity, text in rows:
        lines.append(f"{rule_id} | {a} | {b} | {severity} | {text}")
    lines.append("")
    lines.append("These are demonstration rules, not a pharmacology engine or clinical advice.")
    return "\n".join(lines)


def allergy_records_document() -> str:
    """Runtime source for allergy lookup, so RULE-101 is not build-only."""
    lines = [MARK, "# Allergy and medication records", ""]
    lines.append("Patient | Allergy status | Allergen | Reaction | Status")
    lines.append("--- | --- | --- | --- | ---")
    for p in PATIENTS:
        if p["allergies"]:
            for allergen, reaction, status in p["allergies"]:
                lines.append(f"{p['id']} | {p['allergy_status']} | {allergen} | {reaction} | {status}")
        else:
            lines.append(f"{p['id']} | {p['allergy_status']} |  |  |")
    lines.append("")
    lines.append("These records are synthetic and are the runtime source for allergy lookup.")
    return "\n".join(lines)


def build() -> tuple[dict, list[tuple[Path, str]]]:
    notes, labs, prescriptions, encounters = [], [], [], []
    for patient in PATIENTS:
        for index, (date, kind, text) in enumerate(patient["encounters"], start=1):
            encounters.append((patient["id"], date, kind, text))
            notes.append({"patient": patient["id"], "date": date, "kind": kind, "text": text})
        for index, lab in enumerate(patient["labs"], start=1):
            labs.append({"patient": patient["id"], "analyte": lab[0], "value": lab[1],
                         "unit": lab[2], "reference": lab[3], "flag": lab[4], "sequence": index})
        for index, med in enumerate(patient["medications"], start=1):
            prescriptions.append({"patient": patient["id"], "name": med[0], "strength": med[1],
                                 "direction": med[2], "indication": med[3], "status": med[4],
                                 "sequence": index})

    records = {
        "synthetic": True,
        "note": "All records are fabricated for a software demo.",
        "patients": [
            {
                "id": p["id"],
                "age_band": p["age_band"],
                "conditions": p["conditions"],
                "allergy_status": p["allergy_status"],
                "allergies": p["allergies"],
            }
            for p in PATIENTS
        ],
        "notes": notes,
        "labs": labs,
        "prescriptions": prescriptions,
        "encounters": [{"patient": e[0], "date": e[1], "kind": e[2], "text": e[3]} for e in encounters],
    }

    docs: list[tuple[Path, str]] = []
    clinical = SEED / "knowledge" / "clinical"
    pharmacy = SEED / "knowledge" / "pharmacy"
    billing = SEED / "knowledge" / "billing"

    # 6 encounter documents: two per patient
    for patient in PATIENTS:
        chunks = [patient["encounters"][0:2], patient["encounters"][2:4]]
        for part, chunk in enumerate(chunks, start=1):
            path = clinical / f"encounter-{patient['id']}-notes-{part}.md"
            docs.append((path, note_document(patient, chunk) + "\n"))
    # 3 lab documents
    for patient in PATIENTS:
        path = clinical / f"labs-{patient['id']}.md"
        docs.append((path, lab_document(patient) + "\n"))
    # pharmacy: rules, catalogue and runtime allergy records
    path = pharmacy / "rules-interactions.md"
    docs.append((path, rules_document("Interaction rules", INTERACTION_RULES) + "\n"))
    path = pharmacy / "rules-allergy-contraindication.md"
    docs.append((path, rules_document("Allergy and contraindication rules", ALLERGY_RULES) + "\n"))
    path = pharmacy / "allergy-records.md"
    docs.append((path, allergy_records_document() + "\n"))
    path = pharmacy / "medications-catalogue.csv"
    seen: set[str] = set()
    rows = []
    for p in PATIENTS:
        for med in p["medications"]:
            if med[0] in seen:
                continue
            seen.add(med[0])
            rows.append(f"{med[0]},{med[1]},{'tablet' if 'mg' in med[1] else 'inhaler'}")
    docs.append((path, "name,strength,form\n" + "\n".join(rows) + "\n"))
    # billing: dictionary and codes
    path = billing / "billing-data-dictionary.md"
    docs.append((path, BILLING_DICTIONARY + "\n"))
    path = billing / "charge-codes.csv"
    docs.append((path, CHARGE_CODES))

    return records, docs


def clinical_terms(records: dict) -> set[str]:
    """Clinical data vocabulary derived from the dataset, not a hardcoded list."""
    terms = set()
    for patient in records["patients"]:
        for allergy in patient.get("allergies") or []:
            if isinstance(allergy, str):
                terms.add(allergy.lower())
            elif isinstance(allergy, (list, tuple)):
                terms.update(str(x).lower() for x in allergy)
    for lab in records["labs"]:
        terms.add(str(lab["analyte"]).lower())
    for med in records["prescriptions"]:
        terms.add(str(med["name"]).lower())
    return terms


def verify(records: dict, docs: list[tuple[Path, str]]) -> list[str]:
    problems: list[str] = []
    if len(records["notes"]) != 12:
        problems.append(f"expected 12 notes, got {len(records['notes'])}")
    if len(records["labs"]) != 8:
        problems.append(f"expected 8 labs, got {len(records['labs'])}")
    if len(records["prescriptions"]) != 10:
        problems.append(f"expected 10 prescriptions, got {len(records['prescriptions'])}")
    if len(records["encounters"]) != 12:
        problems.append(f"expected 12 encounters, got {len(records['encounters'])}")
    if len(PATIENTS) != 3:
        problems.append("expected 3 patients")

    statuses = {p["allergy_status"] for p in PATIENTS}
    if "not_recorded" not in statuses or "recorded_none" not in statuses:
        problems.append("expected both recorded_none and not_recorded allergy statuses")
    if len(docs) != 15:
        problems.append(f"expected 15 knowledge documents, got {len(docs)}")

    terms = clinical_terms(records)
    for path, text in docs:
        low = text.lower()
        if "billing" in path.parts:
            # CSVs cannot carry a text header line without breaking parsing, so the
            # marker is exempt for CSVs and the check validates columns and absence
            # of clinical data instead.
            if path.suffix == ".csv":
                if not text.strip() or "code,description" not in low:
                    problems.append(f"empty or malformed csv: {path.name}")
            elif "[synthetic data]" not in low:
                problems.append(f"missing synthetic marker: {path.name}")
            hits = sorted(t for t in terms if t in low)
            if hits:
                problems.append(f"clinical data found in billing file {path.name}: {', '.join(hits)}")
        elif path.suffix == ".md" and "[synthetic data]" not in low:
            problems.append(f"missing synthetic marker: {path.name}")

    # --check validates the committed records.json, not just the in-memory build
    committed = SEED / "records.json"
    if committed.exists() and "--check" in sys.argv:
        try:
            loaded = json.loads(committed.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            problems.append(f"records.json is not valid JSON: {exc}")
        else:
            if json.dumps(loaded.get("patients"), sort_keys=True, default=str) != json.dumps(records["patients"], sort_keys=True, default=str):
                problems.append("records.json patients do not match the generated data")
            for key in ("notes", "labs", "prescriptions", "encounters"):
                if len(loaded.get(key, [])) != len(records[key]):
                    problems.append(f"records.json {key} length differs from generated data")

    return problems


def write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def main() -> int:
    records, docs = build()
    problems = verify(records, docs)
    if "--check" in sys.argv:
        if problems:
            print("CHECK FAILED")
            for problem in problems:
                print(" -", problem)
            return 1
        print(f"CHECK OK: {len(records['notes'])} notes, {len(records['labs'])} labs, "
              f"{len(records['prescriptions'])} prescriptions, "
              f"{len(records['encounters'])} encounters, {len(docs)} documents")
        return 0

    if problems:
        print("REFUSING TO WRITE: check failed")
        for problem in problems:
            print(" -", problem)
        return 1

    for path, text in docs:
        write_atomic(path, text)
    write_atomic(SEED / "records.json", json.dumps(records, indent=2) + "\n")
    print(f"WROTE {len(docs)} documents and records.json")
    for path, _ in docs:
        print(" -", path.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())