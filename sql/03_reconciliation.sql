WITH batches AS (
 SELECT rev, count(*) expected,sum(copies) received,sum(copies=0) missing,
 sum(copies>1) duplicates,sum(disposition='Quarantine') quarantined,
 sum(disposition='Ready') ready,sum(disposition='Hold') held,
 sum(source_lines) source_lines,sum(target_lines) target_lines,
 sum(source_service<>target_service AND target_lines>0) mapped_differences
 FROM fact_submission GROUP BY rev)
SELECT *, expected-received+duplicates-missing AS envelope_gap,
 expected-ready-held-quarantined-missing AS disposition_gap FROM batches ORDER BY rev;
