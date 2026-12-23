SELECT rev,rule,issue,dimension,count(*) AS checks,
 sum(result='Fail') AS findings,sum(result='Pending') AS deferred,
 sum(result='Skip') AS skipped
FROM fact_validation JOIN dim_rule USING(rule)
GROUP BY rev,rule ORDER BY rev,rule;
