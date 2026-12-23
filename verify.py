"""Independent acceptance checks on the release exports."""
from pathlib import Path
import csv,zipfile,sqlite3
from xml.etree import ElementTree as ET
from collections import Counter

root=Path(__file__).resolve().parent
docs=root/'docs'
def read(name):
    with (docs/(name+'.csv')).open(encoding='utf8') as f:
        return list(csv.DictReader(f))

rows=read('comparison')
assert len(rows)==len({r['id'] for r in rows})==10000
assert len(read('rules'))==30
assert len(list(docs.glob('*.csv')))==17
for key,ready in zip(['initial','middle','replay'],[5320,7224,6878]):
    assert sum(not row[key] for row in rows)==ready
assert sum(bool(x['initial']) and not x['replay'] for x in rows)==1771
assert sum(not x['initial'] and bool(x['replay']) for x in rows)==213
assert len([x for x in rows if 'R03' in x['replay']])==63
assert Counter(x['disposition'] for x in rows)==dict(Ready=6878,Missing=616,Quarantine=578,Hold=1928)
assert sum(int(r['open_tickets']) for r in rows)==sum(not r['closed'] for r in read('tickets'))
assert all(int(r['envelope_gap'])==int(r['disposition_gap'])==0 for r in read('reconciliation'))
assert '__DATA__' not in (docs/'index.html').read_text(encoding='utf8')
with zipfile.ZipFile(docs/'audit.xlsx') as z:
    assert z.testzip() is None
    for i in range(1,5):
        sheet=ET.fromstring(z.read(f'xl/worksheets/sheet{i}.xml'))
        assert not sheet.findall('.//{*}c[@t="e"]')
        if i==1:
            for col,val in zip('CDEFGHIJ',[10000,5320,6878,1771,213,.532,.6878,3122]):
                assert abs(float(sheet.find(f'.//{{*}}c[@r="{col}10"]/{{*}}v').text)-val)<1e-8
db=sqlite3.connect(root/'intake.sqlite')
assert db.execute('SELECT count(*) FROM fact_validation').fetchone()[0]==900000
assert not list(db.execute('PRAGMA foreign_key_check'))
db.close()
print('PASS: cohort, outcomes, controls, audit workbook and SQLite integrity')
