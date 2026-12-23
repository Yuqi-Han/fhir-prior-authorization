import unittest
import sqlite3
import json
from pathlib import Path
from fixtures import make,scenario
from pipeline import batch,transition,ROOT
from rules import RULES,assess


class Controls(unittest.TestCase):
    def test_clean(self):
        self.assertEqual(assess(*make(1,1,[])),([],[]))

    def test_identity(self):
        flags,pending=assess(*make(92,1,[3]))
        self.assertEqual(flags,['R03'])
        self.assertEqual(pending,['R05','R09','R19','R20'])

    def test_repair(self):
        b,*rest=make(1,1,[3,9])
        next(x['resource'] for x in b['entry'] if x['resource']['resourceType']=='Claim')['patient']={'reference':'Patient/PA-0001'}
        self.assertEqual(assess(b,*rest)[0],['R09'])

    def test_multi_line(self):
        self.assertEqual(assess(*make(7,1,[])),([],[]))

    def test_dates_inclusive(self):
        b,*rest=make(7,1,[])
        resources={x['resource']['resourceType']:x['resource'] for x in b['entry']}
        d=resources['Claim']['created']
        resources['Coverage']['period']=dict(start=d,end=d)
        self.assertEqual(assess(b,*rest),([],[]))

    def test_no_window(self):
        self.assertEqual(assess(*make(1,1,[12])),(['R12'],['R07']))

    def test_duplicate(self):
        self.assertEqual(assess(*make(1,1,[1,9])),(['R01'],[]))

    def test_empty_document(self):
        self.assertEqual(assess(*make(1,1,[14]))[0],['R14'])

    def test_missing_status(self):
        self.assertEqual(assess(*make(1,1,[11]))[0],['R11'])

    def test_bad_shape(self):
        for bad in [None,{},'malformed',{'resourceType':'Bundle','type':'collection','entry':[]}]:
            self.assertIn('R28',assess(bad,[])[0])

    def test_distinct_paths(self):
        self.assertEqual(transition([['A','B'],['A'],['A']]),'Partial')
        self.assertEqual(transition([['A'],[],['A']]),'Reopened')
        self.assertEqual(transition([[],[],['A']]),'Regression')
        self.assertEqual(transition([['A'],['B'],['B']]),'Changed')

    def test_reproducible(self):
        self.assertEqual(scenario(929),scenario(929))


def check_rule(n):
    def test(self):
        self.assertIn(f'R{n:02}',assess(*make(7,1,[n]))[0])
    return test


for i in range(1,len(RULES)+1):
    setattr(Controls,f'test_rule_{i:02}',check_rule(i))


class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db=sqlite3.connect(':memory:')
        cls.db.row_factory=sqlite3.Row
        batch(cls.db,150)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def scalar(self,q):
        return self.db.execute(q).fetchone()[0]

    def test_foreign_keys(self):
        self.assertFalse(list(self.db.execute('pragma foreign_key_check')))

    def test_cardinality(self):
        self.assertEqual(self.scalar('SELECT count(*) FROM fact_validation'),13500)

    def test_missing(self):
        self.assertEqual(self.scalar('SELECT count(*) FROM fact_submission WHERE copies=0'),
                         self.scalar("SELECT count(*) FROM fact_exception WHERE rule='R26'"))

    def test_sql(self):
        for f in sorted((ROOT/'sql').glob('*.sql'))[1:]:
            rows=list(self.db.execute(f.read_text()))
            if 'reconciliation' in f.name:
                self.assertTrue(all(r['envelope_gap']==r['disposition_gap']==0 for r in rows))

    def test_reopened(self):
        self.assertEqual(self.scalar("SELECT sum(reopened) FROM fact_ticket WHERE id='PA-0017'"),1)

    def test_no_secondary(self):
        self.assertEqual(self.scalar("SELECT count(*) FROM fact_ticket WHERE id='PA-0092'"),1)

    def test_clock(self):
        self.assertEqual(self.scalar('SELECT count(*) FROM fact_ticket WHERE age_hours<0 OR closed<opened'),0)

    def test_ticket_end(self):
        self.assertEqual(self.scalar("""SELECT count(*) FROM fact_ticket t WHERE t.state<>
        (SELECT current FROM audit_log a WHERE a.ticket=t.ticket ORDER BY step DESC LIMIT 1)"""),0)
