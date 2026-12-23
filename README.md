# Healthcare interoperability and prior authorization data governance

[![Intake checks](https://github.com/Yuqi-Han/fhir-prior-authorization/actions/workflows/checks.yml/badge.svg)](https://github.com/Yuqi-Han/fhir-prior-authorization/actions/workflows/checks.yml)

[Explore the read-only dashboard](https://yuqi-han.github.io/fhir-prior-authorization/) · [Download the Excel audit workbook](https://yuqi-han.github.io/fhir-prior-authorization/audit.xlsx) · [Review rules](docs/rules.csv) · [Read the method](method.md)

**Which records can enter human review, and what should the operations team investigate first?** This independent study follows 10,000 fictional requests through three deliveries. Python checks FHIR R4 resource links and delivery controls. SQLite retains decisions, deferred checks and ticket events. All results describe a designed simulation.

[![Dashboard showing first and final readiness and delivery exceptions](overview.png)](https://yuqi-han.github.io/fhir-prior-authorization/)

## Executive review

| Delivery | Ready | On hold | Quarantined | Missing |
|---|---:|---:|---:|---:|
| Initial | 5,320 | 4,314 | 366 | 0 |
| Second | 7,224 | 1,755 | 129 | 892 |
| Final | 6,878 | 1,928 | 578 | 616 |

1. **Ask the interface team to reconcile the final feed.** 9,924 copies include 540 extras. That leaves 9,384 distinct submissions and 616 missing requests. A simple row count would understate the gap. [Batch controls](docs/reconciliation.csv)
2. **Investigate the drop after the second delivery.** 934 holds cleared but 1,280 previously ready requests failed. Across the full study, 1,771 initial holds cleared and 213 initially ready requests ended on hold. Net readiness rose by 1,558 requests, or 15.58 percentage points. [Transition counts](docs/replay.csv)
3. **Resolve identity before escalating mismatches.** In the last delivery, 63 unresolved patient references deferred four checks each. Those 252 deferred evaluations are not confirmed mismatches. Review independent document mismatches separately. [Dependency analysis](docs/root_cause.csv)

## Three cases to try

In Request history, search for an ID and select it. Use Reset before switching cases.

- **PA-0092** demonstrates why an unresolved patient link should not create four extra investigations. Compare the [initial](examples/92-0.json) and [final](examples/92-2.json) collections.
- **PA-0055** starts with a beneficiary mismatch and missing evidence. Only the evidence finding survives the second delivery.
- **PA-0017** passes the second check and fails again on the third. Trace its reopened ticket in the [event log](docs/audit.csv).

## Architecture and reproducibility

```mermaid
flowchart LR
  A[Synthetic R4 collections] --> B[Validate and defer]
  B --> C[SQLite history]
  C --> D[Reconcile deliveries]
  C --> E[Track tickets]
  D --> F[Read-only reports]
  E --> F
```

Use Python 3.12. The core pipeline needs only the standard library. From the repository root run

```sh
python -m unittest -v
python pipeline.py
python verify.py
```

Open `docs/index.html` offline. The build replaces the generated study database, examples and reports. Keep experimental edits elsewhere. The release workbook and screenshot are snapshots. The online site serves only the contents of docs. Windows and Ubuntu rebuild the study through GitHub Actions.

| Inspect | Files |
|---|---|
| Generator and policy | [Synthetic scenarios](fixtures.py), [30 rules](rules.py), [field lineage](lineage.csv) |
| Storage | [Schema](sql/01_schema.sql), [10 SQL analyses](sql/), [pipeline](pipeline.py) |
| Quality | [Validation totals](docs/quality.csv), [service mapping](docs/mapping.csv), [quarantine](docs/quarantine.csv) |
| Operations | [SLA](docs/sla.csv), [exceptions](docs/exceptions.csv), [tickets](docs/tickets.csv) |
| Acceptance | [Unit tests](test_pipeline.py), [browser checks](smoke.py), [schema sample](validate_r4.py) |

The study processes synthetic records only. It never makes care decisions, transmits requests or fetches attachments. The request and response examples model selected workflow concepts. No live payer integration, full implementation guide certification or production outcomes are claimed.
