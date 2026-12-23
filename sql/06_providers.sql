SELECT provider,service,count(*) AS requests,sum(flags<>'') blocked,
 round(100.0*sum(flags<>'')/count(*),2) hold_pct FROM fact_authorization JOIN fact_submission USING(id)
WHERE rev=3 GROUP BY provider,service ORDER BY hold_pct DESC,provider,service;
