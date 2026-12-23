WITH history AS (
 SELECT id, rev,flags,lag(flags) OVER(PARTITION BY id ORDER BY rev) prior,
 lead(flags) OVER(PARTITION BY id ORDER BY rev) following FROM fact_submission)
SELECT rev, count(*) attempts, sum(prior<>'' AND flags='') cleared,
 sum(prior='' AND flags<>'') new_holds, sum(prior<>'' AND flags='' AND following<>'') temporary_clearances
FROM history GROUP BY rev ORDER BY rev;
