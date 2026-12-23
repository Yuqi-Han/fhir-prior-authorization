-- Independent anti-join against received envelopes
SELECT a.id,v.rev FROM fact_authorization a CROSS JOIN
 (SELECT 1 rev UNION ALL SELECT 2 UNION ALL SELECT 3) v
LEFT JOIN fact_submission s ON s.id=a.id AND s.rev=v.rev AND s.copies>0
WHERE s.id IS NULL ORDER BY a.id,v.rev;
