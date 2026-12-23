SELECT rev, rule, result, count(*) AS requests FROM fact_validation v
WHERE rule IN ('R05','R09','R19','R20') AND EXISTS (
 SELECT 1 FROM fact_exception e WHERE e.id=v.id AND e.rev=v.rev AND e.rule='R03')
GROUP BY rev,rule,result ORDER BY rev,rule;
