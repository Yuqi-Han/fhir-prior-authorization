# Method and limitations

## Scope and standards

The cohort covers January through June 2026. Each request has one synthetic patient, one service group, one plan, one provider and three expected snapshots. [FHIR R4](https://hl7.org/fhir/R4/) supplies the resource vocabulary. The local policy assumes every case needs documentation.

| Workflow concept | Evidence | Boundary |
|---|---|---|
| Coverage requirements discovery (CRD) | Patient, Coverage, Organization and ServiceRequest | The scenario supplies the requirement. No coverage discovery call runs. |
| Documentation templates and rules (DTR) | Condition, Practitioner, Questionnaire, QuestionnaireResponse and DocumentReference | Check a local evidence form and links. No external forms or attachments are retrieved. |
| Prior authorization support (PAS) | Claim with preauthorization use and a queued ClaimResponse in a collection Bundle | Verify a reference. A queued response is illustrative. No adjudication occurs. |

Inspect [Claim](https://hl7.org/fhir/R4/claim.html), [Coverage](https://hl7.org/fhir/R4/coverage.html) and [validation guidance](https://hl7.org/fhir/R4/validation.html). To test structure, install jsonschema 4.x and run `python validate_r4.py fhir.schema.json.zip` with the [R4 schema archive](https://hl7.org/fhir/R4/fhir.schema.json.zip). The offline test expects three clean samples and one rejected date. The published rules run separately. They check relative references, local cardinality and business policy. Terminology bindings, profiles and complete FHIRPath invariants remain out of scope. Deliberately malformed fixtures test failure handling.

## Reading the numbers

- Each revision expects 10,000 requests. Each request has zero, one or two copies. The first copy supplies the representative line count, and a second copy triggers quarantine. Source line counts include expected missing submissions. Field reconciliation compares service labels and line count. Two lines can share a category.
- The SQL grain is request × revision × rule. Fail creates an exception. Pending means a prerequisite could not be evaluated. Skip means no trustworthy record was available. Pass means no flag for this local check. Duplicate resource IDs and malformed records stop resource inspection. Missing coverage defers coverage checks. Missing documents defer checks on their contents.
- Status order is missing, quarantine, hold, ready. The release fails on an unexplained control gap. Synthetic data issues stay visible. The 17 CSV exports use full cohorts. Search narrows the on-screen table and its selection export. Filters on owner, severity and dimension select requests with matching final findings.
- Path labels prioritize missing, final pass (stable or cleared), reopened after a middle pass, regression from initial readiness, changed findings, partial reduction and unresolved. A path describes a request. A ticket reopens only if the same rule fails after a pass. Aggregate transitions compare exact snapshots regardless of path label.
- Policy timing is fictional. Batches arrive at hour 0, 4–19 and 38–52 relative to each request date. The audit cutoff is hour 72. R25 checks an independent source delay field over 24 hours. A ticket stays open through deferred or skipped checks until it passes. Assignment and progress events occur after one and two hours. Escalation is recorded at the target when elapsed time exceeds it. The closed-ticket SLA denominator excludes open tickets. Mean and median use elapsed hours. No holiday adjustment or statutory deadline is implied.
- Every record is fictional. The generator uses deterministic seeds and deliberately stresses missing, duplicate and late deliveries. Rates are illustrative and unsuitable for estimating savings or comparing real providers. Request IDs and example resources must never be replaced with real data on this site.

## Review protocol

Start with batch controls. Trace a missing ID with the [anti-join](sql/11_missing.sql). Verify source labels in mapping.csv. Use exceptions.csv to identify concurrent failures. Priority 1 is the shortest response target with ties broken by code. It is a routing aid. Independent failures remain actionable. Restore invalid links before reassessing deferred identity checks. Retain the original and subsequent events together. Historical rebuilds replace the local database, so archive a copy before changing policies.

The Excel workbook is the v2.0 release snapshot from executive.csv, reconciliation.csv, sla.csv and rules.csv. It includes live rate and gap formulas. Regenerating different scenarios requires refreshing those source values. For browser tests install Playwright and Chromium, then run `python smoke.py`. Add `--capture` to refresh the screenshot.
