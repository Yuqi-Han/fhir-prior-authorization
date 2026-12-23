WITH outcomes AS (
 SELECT id,max(CASE WHEN rev=1 THEN flags END) first_flags,max(CASE WHEN rev=3 THEN flags END) last_flags
 FROM fact_submission GROUP BY id)
SELECT service,count(*) requests,sum(first_flags='') first_ready,sum(last_flags='') final_ready,
 sum(first_flags<>'' AND last_flags='') cleared,sum(first_flags='' AND last_flags<>'') regressions
FROM outcomes JOIN fact_authorization USING(id) GROUP BY service ORDER BY service;
