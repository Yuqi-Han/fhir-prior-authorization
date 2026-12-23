# FHIR prior authorization | Intake quality

Which requests can move to human review after a corrected delivery, and which still have unresolved data issues?

[Open the dashboard](https://yuqi-han.github.io/fhir-prior-authorization/) · [Compare both deliveries](docs/comparison.csv) · [Rule catalog](docs/rules.csv) · [Method and limits](method.md)

## Findings from 600 synthetic requests

| Data quality outcome | Initial | Replay |
|---|---:|---:|
| Ready for review | 290 | 514 |
| On hold | 310 | 86 |
| Ready share | 48.3% | 85.7% |

Of 310 initial holds, 224 cleared in a simulated second delivery. The 37.3 percentage point increase uses unrounded counts. The generator deliberately fixes selected errors, so the change measures the scenario design. It cannot establish operational impact.

**What to investigate first.** 35 of the 86 remaining holds lack a resolvable evidence link. Check the provider interface before requesting new documentation. Review the 12 document subject mismatches separately, even when a request has other issues. A missing patient link can cause more than one check to fail.

## Try a case

1. Select **Evidence missing** and open **PA-0020**. Its evidence link is still missing. The document resource alone is insufficient.
2. Reset, choose **Cleared** and find **PA-0055**. Compare [initial](examples/55-0.json) and [replay](examples/55-1.json). A beneficiary mismatch and missing evidence link account for one held request.
3. Compare [PA-0017 before](examples/17-0.json) and [after](examples/17-1.json). The document subject changed. The dashboard exposes only case IDs, service groups, outcomes and rule codes.

## Reproduce locally

Use Python 3.10 or later with SQLite. No downloads, credentials or external services are required after checkout.

```sh
python pipeline.py
python -m unittest -v
```

Open `docs/index.html` locally. The service selector changes the cards and charts. Rule, outcome and search filters apply to the table. Both CSV exports always cover the full dataset.

[Python](pipeline.py) creates two synthetic FHIR-shaped collections per request and checks references within each collection. [SQLite](schema.sql) records findings at request, revision and rule level, then compares snapshots at request level. [Tests](test_pipeline.py) cover boundary dates, invalid shapes, duplicate IDs, reconciliation and replay.

This independent project contains fictional data only. It does not approve, deny or predict care, submit transactions, or implement an HL7 conformance validator. Never load real records into this public demo.
