PRAGMA foreign_keys=ON;
CREATE TABLE dim_patient(patient TEXT PRIMARY KEY);
CREATE TABLE dim_provider(provider TEXT PRIMARY KEY);
CREATE TABLE dim_plan(plan TEXT PRIMARY KEY);
CREATE TABLE dim_service(service TEXT PRIMARY KEY);
CREATE TABLE dim_date(day TEXT PRIMARY KEY);
CREATE TABLE dim_rule(rule TEXT PRIMARY KEY,issue,path,owner,dimension,severity,hours INTEGER,action,version,steward,evidence);
CREATE TABLE fact_authorization(id TEXT PRIMARY KEY,patient REFERENCES dim_patient,service REFERENCES dim_service,
 provider REFERENCES dim_provider,plan REFERENCES dim_plan, day REFERENCES dim_date);
CREATE TABLE fact_submission(id REFERENCES fact_authorization,rev INTEGER,copies INTEGER,lag_hours INTEGER,
 source_lines,target_lines,source_service,target_service,disposition,flags,pending,PRIMARY KEY(id,rev));
CREATE TABLE fact_validation(id,rev,rule REFERENCES dim_rule,result,PRIMARY KEY(id,rev,rule),
 FOREIGN KEY(id,rev) REFERENCES fact_submission);
CREATE TABLE fact_exception(id,rev,rule,priority,PRIMARY KEY(id,rev,rule),
 FOREIGN KEY(id,rev,rule) REFERENCES fact_validation);
CREATE TABLE fact_ticket(ticket TEXT PRIMARY KEY,id REFERENCES fact_authorization,rule REFERENCES dim_rule,
 opened,closed,age_hours INTEGER,state,breached INTEGER,reopened INTEGER);
CREATE TABLE audit_log(ticket REFERENCES fact_ticket,step INTEGER,occurred,previous,current,actor,batch,evidence,
 PRIMARY KEY(ticket,step));
CREATE INDEX by_rule ON fact_validation(rev,rule);
CREATE INDEX by_request ON fact_ticket(id);
