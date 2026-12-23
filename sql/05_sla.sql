WITH ranked AS (
 SELECT owner,age_hours,row_number() OVER(PARTITION BY owner ORDER BY age_hours) rn,
 count(*) OVER(PARTITION BY owner) n FROM fact_ticket JOIN dim_rule USING(rule) WHERE closed IS NOT NULL),
 med AS (SELECT owner,avg(age_hours) median_hours FROM ranked WHERE rn IN ((n+1)/2,(n+2)/2) GROUP BY owner)
SELECT owner,count(*) tickets,count(closed) closed,sum(closed IS NULL) backlog,
 sum(closed IS NULL AND breached) overdue,sum(reopened) reopened,
 round(avg(CASE WHEN closed IS NOT NULL THEN age_hours END),2) mean_hours, median_hours,
 round(avg(CASE WHEN closed IS NOT NULL THEN 1.0-breached END)*100,2) on_time_pct
FROM fact_ticket JOIN dim_rule USING(rule) LEFT JOIN med USING(owner) GROUP BY owner ORDER BY owner;
