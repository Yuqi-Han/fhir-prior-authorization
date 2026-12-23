"""Run the synthetic prior authorization intake experiment. Python 3.10+."""
import csv
import json
import sqlite3
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = "https://demo.invalid/fhir/"
SERVICES = ("Imaging", "Therapy", "Equipment")
RULES = {
    "R01": ("Ambiguous resource ID", "Interface team", "Remove repeated entries and re-export."),
    "R02": ("Invalid request", "Intake", "Check active status and preauthorization use."),
    "R03": ("Patient unresolved", "Registration", "Reconcile the patient reference."),
    "R04": ("Coverage unresolved", "Enrollment", "Restore the focal coverage link."),
    "R05": ("Beneficiary mismatch", "Enrollment", "Verify the subscriber mapping at source."),
    "R06": ("Coverage inactive", "Enrollment", "Confirm coverage status with the source."),
    "R07": ("Service outside period", "Enrollment", "Verify coverage dates and service date."),
    "R08": ("Evidence missing", "Provider office", "Attach the requested document reference."),
    "R09": ("Evidence mismatch", "Privacy review", "Isolate the document and verify its subject."),
    "R10": ("Provider unresolved", "Directory", "Check the submitting organization ID."),
}


def ref(key):
    return {"reference": key}


def coding(system, code):
    return {"coding": [{"system": system, "code": code}]}


def bundle(i, revision):
    """Fixed simulation. A subset of source problems persists at second delivery."""
    key = f"PA-{i:04d}"
    pat = ref("Patient/" + key)
    service = SERVICES[(i // 5 + i) % 3]
    doc = dict(resourceType="DocumentReference", id=key, status="current", subject=pat,
               content=[{"attachment": {"url": "https://example.invalid/" + key, "title": "Demo evidence"}}])
    cover = dict(resourceType="Coverage", id=key, status="active", beneficiary=pat,
                 period={"start": "2026-01-01", "end": "2026-12-31"}, payor=[ref("Organization/plan")])
    claim = dict(resourceType="Claim", id=key, status="active", use="preauthorization",
                 type=coding("http://terminology.hl7.org/CodeSystem/claim-type", "professional"),
                 patient=pat, created="2026-06-01", provider=ref("Organization/clinic"),
                 priority=coding("http://terminology.hl7.org/CodeSystem/processpriority", "normal"),
                 insurance=[dict(sequence=1, focal=True, coverage=ref("Coverage/" + key))],
                 supportingInfo=[dict(sequence=1, category={"text": "Demo evidence"},
                                      valueReference=ref("DocumentReference/" + key))],
                 item=[dict(sequence=1, servicedDate="2026-06-15", productOrService={"text": service})])
    resources = [claim, dict(resourceType="Patient", id=key), cover, doc,
                 dict(resourceType="Organization", id="clinic"), dict(resourceType="Organization", id="plan")]
    if not revision or i % 4 == 0:
        if i % 5 == 0 or (service == "Imaging" and i % 7 == 0):
            claim.pop("supportingInfo")
        if i % 11 == 0:
            cover["beneficiary"] = ref("Patient/other")
        if i % 13 == 0:
            cover["period"]["end"] = "2026-06-14"
        if i % 17 == 0:
            doc["subject"] = ref("Patient/other")
        if i % 19 == 0:
            claim["provider"] = ref("Organization/missing")
        if i % 23 == 0:
            claim["patient"] = ref("Patient/missing")
        if i % 29 == 0:
            cover["status"] = "cancelled"
        if i % 31 == 0:
            claim["insurance"][0]["coverage"] = ref("Coverage/missing")
        if i % 37 == 0:
            resources.append(doc)
        if i % 41 == 0:
            claim["use"] = "claim"
    return dict(resourceType="Bundle", type="collection", id=key, entry=[
        {"fullUrl": BASE + r["resourceType"] + "/" + r["id"], "resource": r} for r in resources])


def inspect(b):
    """Closed fixture contract. Reject unsupported shapes instead of reporting them ready."""
    from datetime import date
    if b["resourceType"] != "Bundle" or b["type"] != "collection":
        raise ValueError("Expected collection")
    rows = [e["resource"] for e in b["entry"]]
    index = {r["resourceType"] + "/" + r["id"]: r for r in rows}
    claims = [r for r in rows if r["resourceType"] == "Claim"]
    if len(claims) != 1 or claims[0]["id"] != b["id"]:
        raise ValueError("Expected one matching claim")
    c = claims[0]
    if len(c["item"]) != 1 or len(c["insurance"]) != 1 or not c["insurance"][0]["focal"]:
        raise ValueError("Unsupported cardinality")
    service = c["item"][0]["productOrService"]["text"]
    if service not in SERVICES:
        raise ValueError("Unknown service")
    def resolve(link, kind):
        r = index.get(link.get("reference"))
        return r if r and r["resourceType"] == kind else None
    errors = []
    if len(index) != len(rows):
        errors.append("R01")
    if c.get("status") != "active" or c.get("use") != "preauthorization":
        errors.append("R02")
    patient = c.get("patient", {})
    if not resolve(patient, "Patient"):
        errors.append("R03")
    policy = resolve(c["insurance"][0].get("coverage", {}), "Coverage")
    if not policy:
        errors.append("R04")
    else:
        if policy.get("beneficiary") != patient:
            errors.append("R05")
        if policy.get("status") != "active":
            errors.append("R06")
        span = policy["period"]
        if not date.fromisoformat(span["start"]) <= date.fromisoformat(c["item"][0]["servicedDate"]) <= date.fromisoformat(span["end"]):
            errors.append("R07")
    docs = [resolve(x.get("valueReference", {}), "DocumentReference") for x in c.get("supportingInfo", [])]
    if not docs or not all(docs):
        errors.append("R08")
    if any(d and d.get("subject") != patient for d in docs):
        errors.append("R09")
    if not resolve(c.get("provider", {}), "Organization"):
        errors.append("R10")
    return service, errors


def run():
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.executescript((ROOT / "schema.sql").read_text())
    for rev in (0, 1):
        for i in range(1, 601):
            b = bundle(i, rev)
            service, errors = inspect(b)
            db.execute("INSERT INTO intake VALUES(?,?,?)", (b["id"], rev, service))
            db.executemany("INSERT INTO finding VALUES(?,?,?)", [(b["id"], rev, e) for e in errors])
    rows = [dict(r) for r in db.execute("SELECT * FROM comparison ORDER BY id")]
    db.close()
    if len(rows) != 600 or any(r["result"] == "Regression" for r in rows):
        raise ValueError("Unpaired or regressed records")
    return rows


def build():
    rows = run()
    site = ROOT / "docs"
    site.mkdir(exist_ok=True)
    for name, data in [("comparison", rows), ("rules", [dict(code=k, issue=v[0], owner=v[1], action=v[2]) for k,v in RULES.items()])]:
        with (site / (name + ".csv")).open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=data[0])
            writer.writeheader()
            writer.writerows(data)
    page = (ROOT / "template.html").read_text(encoding="utf-8")
    (site / "index.html").write_text(page.replace("__DATA__", json.dumps([rows, RULES])), encoding="utf-8")
    print(Counter(r["result"] for r in rows))


if __name__ == "__main__":
    build()
