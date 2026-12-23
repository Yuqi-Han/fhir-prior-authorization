# Data contract and review guide

## Workflow boundary

The exercise starts after a fictional requirement for authorization has been identified. It checks request data before human review. It does not discover benefit requirements, retrieve clinical documents or implement a CRD, DTR or PAS endpoint.

The input is a deliberately constrained subset modeled on [FHIR R4 Claim](https://hl7.org/fhir/R4/claim.html), [Coverage](https://hl7.org/fhir/R4/coverage.html), [DocumentReference](https://hl7.org/fhir/R4/documentreference.html) and [Bundle](https://hl7.org/fhir/R4/bundle.html). The controls are local demonstration policies. Some invalid fixtures intentionally break reference or uniqueness expectations.

| Input path | Local control | Output |
|---|---|---|
| Resource type and id | One occurrence per local key | R01 |
| Claim.status and use | Active preauthorization | R02 |
| Claim.patient | Relative Patient reference resolves | R03 |
| Claim.insurance[0].coverage | One focal Coverage resolves | R04 |
| Coverage.beneficiary | Equals the patient reference | R05 |
| Coverage.status | Active | R06 |
| Claim.item[0].servicedDate | Within two inclusive ISO date bounds | R07 |
| Claim.supportingInfo[].valueReference | At least one link, each resolves to DocumentReference | R08 |
| DocumentReference.subject | Matches the request patient | R09 |
| Claim.provider | Resolves to Organization | R10 |

The checker expects one claim and line, simple relative references, one focal insurance entry and full dates. Unsupported structures may stop processing. Duplicate keys hold a request, and secondary flags can depend on the last duplicate. Missing coverage skips R05–R07. A missing evidence link skips the subject check for that link. No network request follows any URL.

## Reconciliation

The generator uses IDs 1 through 600. It introduces overlapping deterministic errors for selected multiples. Revision 1 leaves multiples of four unchanged and generates clean records for the rest. A stable request passes both times. An open request has replay flags. A cleared request fails initially and passes on replay. Missing pairs and new regressions stop the build.

The numerator for readiness is distinct requests without findings and the denominator is all paired requests in scope. A customer-facing approval rate cannot be derived. The reports contain no clinical content. Case IDs are synthetic and public. For real systems, access control, retention, terminology validation, lawful data handling and a validated interface contract would require separate review.
