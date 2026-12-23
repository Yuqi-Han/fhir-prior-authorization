SELECT substr(day,1,7) month,rev,count(*) requests,sum(flags='') ready
FROM fact_authorization JOIN fact_submission USING(id) GROUP BY month,rev ORDER BY month,rev;
