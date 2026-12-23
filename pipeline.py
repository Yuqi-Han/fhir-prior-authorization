"""Regenerate the local SQLite study and static reports from fictional inputs."""
import csv
import json
import sqlite3
from pathlib import Path
from datetime import datetime,timedelta
from collections import Counter
from fixtures import context,scenario,make
from rules import RULES,assess

ROOT=Path(__file__).resolve().parent
DOC=ROOT/'docs'
VERSION='2.0'
N=10000


def transition(history):
    a,b,c=map(set,history)
    if 'R26' in c: return 'Missing'
    if not c: return 'Cleared' if a or b else 'Stable'
    if a and not b: return 'Reopened'
    if not a: return 'Regression'
    if c-a: return 'Changed'
    if c<a: return 'Partial'
    return 'Unresolved'


def rank(k):
    return RULES[k]['hours'], k


def batch(db,n):
    db.executescript((ROOT/'sql/01_schema.sql').read_text())
    db.executemany('INSERT INTO dim_rule VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                   [(k,*v.values()) for k,v in RULES.items()])
    for i in range(1,n+1):
        key,service,provider,plan,day=context(i)
        for dim,val in zip(['patient','service','provider','plan','date'],[key,service,provider,plan,day]):
            db.execute('INSERT OR IGNORE INTO dim_'+dim+' VALUES(?)',(val,))
        db.execute('INSERT INTO fact_authorization VALUES(?,?,?,?,?,?)',(key,key,service,provider,plan,day))
        opened={}
        past=set()
        base=datetime.fromisoformat(day)
        clock=[0, 4+i%16, 38+i%15]
        for rev,issues in enumerate(scenario(i),1):
            args=make(i,rev,issues)
            b,expected,copies,lag=args
            flags,pending=assess(*args)
            if i in (17,20,55,92) and copies:
                (ROOT/'examples'/f'{i}-{rev-1}.json').write_text(json.dumps(b,indent=2),encoding='utf8')
            bad=bool(set(flags)&{'R01','R27','R28'})
            status='Missing' if not copies else 'Quarantine' if bad else 'Hold' if flags else 'Ready'
            lines=next(x['resource']['item'] for x in b['entry'] if x['resource']['resourceType']=='Claim') if copies else []
            target=lines[0]['productOrService']['text'] if lines else ''
            db.execute('INSERT INTO fact_submission VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                       (key,rev,copies,lag,len(expected),len(lines),service,target,status,' '.join(flags),' '.join(pending)))
            results={k:'Fail' if k in flags else 'Pending' if k in pending else
                     'Skip' if (bad or not copies) and k not in ('R25','R26','R27') else 'Pass' for k in RULES}
            db.executemany('INSERT INTO fact_validation VALUES(?,?,?,?)',
                           [(key,rev,k,v) for k,v in results.items()])
            for j,k in enumerate(sorted(flags,key=rank),1):
                db.execute('INSERT INTO fact_exception VALUES(?,?,?,?)',(key,rev,k,j))
                if k not in opened:
                    opened[k]=(rev,k in past)
                    past.add(k)
            for k,(start,reopened) in list(opened.items()):
                closed=results[k]=='Pass'
                if not closed and rev!=3:
                    continue
                ticket=f'{key}-{k}-{start}'
                age=(clock[rev-1] if closed else 72)-clock[start-1]
                sla=RULES[k]['hours']
                def stamp(offset):
                    return (base+timedelta(hours=clock[start-1]+offset)).isoformat()
                state='Closed' if closed else 'Escalated' if age>sla else 'In progress'
                db.execute('INSERT INTO fact_ticket VALUES(?,?,?,?,?,?,?,?,?)',
                           (ticket,key,k,stamp(0),stamp(age) if closed else None,age,state,int(age>sla),int(reopened)))
                steps=[(0,'Reopened' if reopened else 'New'),(1,'Assigned'),(2,'In progress')]
                if age>sla:
                    steps.append((sla,'Escalated'))
                if closed:
                    steps.extend([(age-1,'Pending validation'),(age,'Resolved'),(age,'Closed')])
                    del opened[k]
                prev='None'
                for step,(offset,stage) in enumerate(steps):
                    cycle=rev if closed and stage in ('Pending validation','Resolved','Closed') else start
                    db.execute('INSERT INTO audit_log VALUES(?,?,?,?,?,?,?,?)',
                               (ticket,step,stamp(offset),prev,stage,RULES[k]['owner'],f'B{cycle}',f'{key}/{cycle}/{k}'))
                    prev=stage
    db.commit()


def query(db,sql):
    return [dict(r) for r in db.execute(sql)]


def write(name,rows):
    with (DOC/(name+'.csv')).open('w',newline='',encoding='utf8') as f:
        out=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        out.writeheader()
        out.writerows(rows)


def export(db):
    DOC.mkdir(exist_ok=True)
    reports={}
    for path in sorted((ROOT/'sql').glob('*.sql'))[1:]:
        name=path.stem[3:]
        reports[name]=query(db,path.read_text())
        write(name,reports[name])
    if any(r['envelope_gap'] or r['disposition_gap'] for r in reports['reconciliation']):
        raise ValueError('Unbalanced delivery')
    if sum(r['missing'] for r in reports['reconciliation'])!=len(reports['missing']):
        raise ValueError('Missing delivery mismatch')
    write('rules',query(db,'SELECT * FROM dim_rule ORDER BY rule'))
    write('tickets',query(db,'SELECT t.*,owner,severity,hours AS target FROM fact_ticket t JOIN dim_rule USING(rule) ORDER BY ticket'))
    write('audit',query(db,'SELECT * FROM audit_log ORDER BY ticket, step'))
    write('exceptions',query(db,'SELECT * FROM fact_exception ORDER BY id,rev,priority'))
    write('quarantine',query(db,"SELECT * FROM fact_submission WHERE disposition='Quarantine' ORDER BY id,rev"))
    write('mapping',query(db,"SELECT * FROM fact_submission WHERE source_lines<>target_lines OR source_service<>target_service ORDER BY id,rev"))
    compact=[]
    rows=[]
    for row in db.execute("""SELECT a.id,day,service,provider,plan,x.flags,y.flags,z.flags,z.pending,z.disposition,
        coalesce(t.ongoing,0),coalesce(t.late,0)
        FROM fact_authorization a JOIN fact_submission x ON x.id=a.id AND x.rev=1
        JOIN fact_submission y ON y.id=a.id AND y.rev=2 JOIN fact_submission z ON z.id=a.id AND z.rev=3
        LEFT JOIN (SELECT id,count(*) ongoing,sum(breached) late FROM fact_ticket WHERE closed IS NULL GROUP BY id)t
        ON a.id=t.id ORDER BY a.id"""):
        result=transition([v.split() for v in row[5:8]])
        compact.append([*row,result])
        rows.append(dict(zip('id day service provider plan initial middle replay deferred disposition open_tickets overdue result'.split(),compact[-1])))
    if len(rows)!=N: raise ValueError('Missing pair')
    write('comparison',rows)
    tickets=query(db,'SELECT id,rule,age_hours,closed IS NOT NULL done,breached,reopened,ticket FROM fact_ticket ORDER BY ticket')
    summary=[compact,RULES,[list(t.values()) for t in tickets]]
    html=(ROOT/'template.html').read_text(encoding='utf8').replace('__DATA__',json.dumps(summary,separators=(',',':')))
    (DOC/'index.html').write_bytes(html.encode())
    print(Counter(r['result'] for r in rows))
    print(reports['reconciliation'])


def build():
    # Create a fresh snapshot without deleting a user's working database on a failed run.
    stage=ROOT/'stage.sqlite'
    stage.unlink(missing_ok=True)
    db=sqlite3.connect(stage)
    db.row_factory=sqlite3.Row
    try:
        batch(db,N)
        export(db)
    finally:
        db.close()
    stage.replace(ROOT/'intake.sqlite')


if __name__=='__main__':
    build()
