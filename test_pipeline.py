import csv
import json
import unittest
from collections import Counter
from pipeline import ROOT, RULES, bundle, inspect, run, build


class Checks(unittest.TestCase):
    def test_rule_isolation(self):
        for i, expected in enumerate([37,41,23,31,11,29,13,5,17,19],1):
            with self.subTest(rule=i):
                self.assertIn(f"R{i:02d}", inspect(bundle(expected,0))[1])

    def test_clean(self):
        self.assertEqual(inspect(bundle(1,0))[1], [])

    def test_wrong_resource_type(self):
        b=bundle(1,0)
        b["entry"][0]["resource"]["provider"]={"reference":"Patient/PA-0001"}
        self.assertIn("R10",inspect(b)[1])

    def test_inclusive_period(self):
        b=bundle(1,0)
        b["entry"][2]["resource"]["period"]={"start":"2026-06-15","end":"2026-06-15"}
        self.assertEqual(inspect(b)[1],[])

    def test_missing_claim(self):
        b=bundle(2,0)
        b["entry"].pop(0)
        with self.assertRaises(ValueError):
            inspect(b)

    def test_multiple_lines(self):
        b=bundle(1,0)
        b["entry"][0]["resource"]["item"].append({})
        with self.assertRaises(ValueError):
            inspect(b)

    def test_examples_match(self):
        for f in (ROOT/"examples").glob("*.json"):
            i,v=map(int,f.stem.split("-"))
            self.assertEqual(json.loads(f.read_text()),bundle(i,v))

    def test_aggregate(self):
        rows=run()
        self.assertEqual(len(set(r["id"] for r in rows)),600)
        self.assertEqual(Counter(r["result"] for r in rows),{"Stable":290,"Open":86,"Cleared":224})
        self.assertEqual(sum("R08" in r["replay"] for r in rows),35)
        self.assertEqual(rows[54]["initial"],"R05 R08")
        self.assertEqual(rows[54]["replay"],"")

    def test_idempotence(self):
        self.assertEqual(run(),run())

    def test_exports(self):
        build()
        with (ROOT/"docs/comparison.csv").open() as f:
            self.assertEqual(list(csv.DictReader(f)),run())
        page=(ROOT/"docs/index.html").read_text(encoding="utf-8")
        self.assertNotIn("__DATA__",page)
        self.assertNotIn("Patient/",page)
        self.assertTrue(all(title in page for title,_,_ in RULES.values()))
