import json
from pathlib import Path
import sqlite3
import unittest
import pandas as pd
from src.build_powerbi_data import HEADER
from src.powerbi_quality import CASES, inspect_fact, query_kpis

ROOT=Path(__file__).resolve().parents[1]

class PowerBIQualityChecks(unittest.TestCase):
    def setUp(self):
        self.fact=pd.DataFrame([
            ['OL000001','2018-03-01','2018-03-02','2018-03-02','SP|RJ','On time','1','0',''],
            ['OL000002','2018-03-01','2018-03-03','2018-03-04','Unassigned|RJ','Late','3','1','2'],
        ],columns=HEADER)
        self.routes={'SP|RJ','Unassigned|RJ'}

    def test_clean_dates_same_day_missing_review_and_unassigned(self):
        result=inspect_fact(self.fact,self.routes)
        self.assertTrue(all(n==0 for n in result['invalid'].values()))
        self.assertEqual(result['missing_by_column']['Review Score'],1)
        self.assertEqual(result['review_and_outlier_flags']['unassigned_origin_retained'],1)

    def test_corruption_is_detected(self):
        x=self.fact.copy()
        x.loc[0,['Delivery Date','Review Score','Route Key']]=['2018-02-30','9','SP|ZZ']
        x.loc[1,['Order Key','Estimated Date','Delivery Days','Days vs Estimate','Delivery Status']]=['OL000001','2018-02-28','999','1.5','On time']
        invalid=inspect_fact(x,self.routes)['invalid']
        for key,n in {'impossible_or_non_iso_required_dates':1,'review_scores_outside_allowed_values':1,
            'unknown_route_keys':1,'duplicate_order_key_rows':2,'estimate_before_purchase':1,
            'delivery_status_mismatches':1,'delivery_days_mismatches':1,'days_vs_estimate_mismatches':1}.items():
            self.assertEqual(invalid[key],n,key)

    def test_required_blank_and_reversed_delivery_do_not_pass(self):
        x=self.fact.copy(); x.loc[0,'Estimated Date']=''; x.loc[1,'Delivery Date']='2018-02-28'
        invalid=inspect_fact(x,self.routes)['invalid']
        self.assertEqual(invalid['blank_required_cells'],1)
        self.assertEqual(invalid['delivery_before_purchase'],1)

    def test_filter_sql_composes_and_handles_empty_and_status(self):
        with sqlite3.connect(':memory:') as db:
            db.execute('CREATE TABLE fact (month TEXT, seller TEXT, customer TEXT, status TEXT)')
            db.executemany('INSERT INTO fact VALUES (?,?,?,?)',[
                ('2018-03','SP','RJ','Late'),('2018-03','SP','RJ','On time'),
                ('2018-04','SP','RJ','Late'),('2018-03','SP','SP','On time'),
            ])
            self.assertEqual(query_kpis(db,{}),(4,2))
            self.assertEqual(query_kpis(db,{'month':'2018-03','seller':'SP','customer':'RJ'}),(2,1))
            self.assertEqual(query_kpis(db,{'status':'On time'}),(2,0))
            self.assertEqual(query_kpis(db,{'seller':'RR'}),(0,0))

    def test_published_quality_audit_and_filter_cases(self):
        j=json.loads((ROOT/'powerbi'/'v2'/'quality_report.json').read_text())
        self.assertEqual(j['rows'],96203)
        self.assertEqual(j['replay']['mismatched_cells'],0)
        self.assertEqual(j['replay']['actual_cells'],3847)
        self.assertTrue(all(v==0 for v in j['invalid'].values()))
        self.assertEqual({v['name']:(v['orders'],v['late']) for v in j['replay']['cases']},
                         {n:t for n,(_,t) in CASES.items()})
        self.assertTrue(all(v['pass'] for v in j['replay']['cases']))

if __name__=='__main__': unittest.main()
