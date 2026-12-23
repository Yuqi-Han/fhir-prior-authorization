SELECT id,rev,rule,result,path,CASE WHEN result='Pending' THEN 'Resolve prerequisite'
 ELSE 'Isolate for review' END next_step
FROM fact_validation JOIN dim_rule USING(rule)
WHERE dimension='Privacy' AND result IN ('Fail','Pending') ORDER BY rev,id,rule;
