import csv
import json
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class DashboardAssetsTest(unittest.TestCase):
    def test_public_dataset_matches_report_and_months(self):
        with (ROOT/'docs'/'data.json').open(encoding='utf-8') as f:
            dashboard = json.load(f)
        cols = ['month','seller_state','customer_state','orders','late_orders']
        self.assertEqual(dashboard['columns'], cols)
        rows = dashboard['rows']
        self.assertEqual(len(rows),len({tuple(r[:3]) for r in rows}))
        self.assertTrue(all(0 <= r[4] <= r[3] for r in rows))
        summary = json.loads((ROOT/'output'/'summary.json').read_text())
        self.assertEqual(sum(r[3] for r in rows),summary['total_delivered'])
        self.assertEqual(sum(r[4] for r in rows),summary['total_late'])
        self.assertEqual(sum(r[3] for r in rows if r[1]!='Unassigned'),summary['total_route_orders'])
        self.assertEqual(sum(r[4] for r in rows if r[1]!='Unassigned'),summary['total_route_late'])
        by_month = Counter(); late_by_month = Counter()
        for m, _, _, n, late in rows:
            by_month[m] += n; late_by_month[m] += late
        with (ROOT/'output'/'monthly.csv').open(encoding='utf-8',newline='') as f:
            for x in csv.DictReader(f):
                self.assertEqual((by_month[x['month']],late_by_month[x['month']]),(int(x['orders']),int(x['late_orders'])))
        with (ROOT/'docs'/'monthly_routes.csv').open(encoding='utf-8',newline='') as f:
            csv_data=list(csv.reader(f))
        self.assertEqual(csv_data[0],cols)
        self.assertEqual(csv_data[1:],[[str(x) for x in r] for r in rows])
        self.assertEqual([round(x['gap'],1) for x in dashboard['review']],[22.9,2.8])
        self.assertEqual([x['cells'] for x in dashboard['review']],[66,66])

if __name__=='__main__':
    unittest.main()
