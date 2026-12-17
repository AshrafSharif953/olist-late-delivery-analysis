import json
from pathlib import Path
import sqlite3
import unittest
import pandas as pd
from src.build_powerbi_data import HEADER
from src.powerbi_quality import CASES, inspect_fact, query_kpis

ROOT=Path(__file__).resolve().parents[1]


def fact(rows):
    return pd.DataFrame(rows,columns=HEADER)


class PowerBIQualityChecks(unittest.TestCase):
    def setUp(self):
        self.routes={'SP|RJ','Unassigned|RJ'}
        self.clean=fact([
            ['OL000001','2018-03-01','2018-03-02','2018-03-02','SP|RJ','On time','1','0','','2018-03-01','2018-03-01','0','On time'],
            ['OL000002','2018-03-01','2018-03-03','2018-03-04','Unassigned|RJ','Late','3','1','2','2018-03-01','2018-03-02','-1','Transit only'],
            ['OL000003','2018-03-01','2018-03-08','2018-03-09','SP|RJ','Late','8','1','4','2018-03-04','2018-03-02','2','Seller handoff only'],
        ])

    def test_clean_dates_missing_review_and_cause_labels(self):
        result=inspect_fact(self.clean,self.routes)
        self.assertTrue(all(n==0 for n in result['invalid'].values()),result['invalid'])
        self.assertEqual(result['missing_by_column']['Review Score'],1)
        self.assertEqual(result['review_and_outlier_flags']['unassigned_origin_retained'],1)
        self.assertEqual(result['review_and_outlier_flags']['handoff_after_deadline_retained'],1)

    def test_corruption_is_detected(self):
        x=self.clean.copy()
        x.loc[0,['Delivery Date','Review Score','Route Key']]=['2018-02-30','9','SP|ZZ']
        x.loc[1,['Order Key','Estimated Date','Delivery Days','Days vs Estimate','Delivery Status']]=['OL000001','2018-02-28','999','1.5','On time']
        x.loc[2,'Delay Cause']='Both'
        x.loc[2,'Handoff Delay Days']='7'
        invalid=inspect_fact(x,self.routes)['invalid']
        for key,n in {'impossible_or_non_iso_required_dates':1,'review_scores_outside_allowed_values':1,
            'unknown_route_keys':1,'duplicate_order_key_rows':2,'estimate_before_purchase':1,
            'delivery_status_mismatches':1,'delivery_days_mismatches':1,'days_vs_estimate_mismatches':1,
            'delay_cause_mismatches':1,'handoff_delay_mismatches':1}.items():
            self.assertEqual(invalid[key],n,key)

    def test_required_blank_and_reversed_delivery_do_not_pass(self):
        x=self.clean.copy(); x.loc[0,'Estimated Date']=''; x.loc[1,'Delivery Date']='2018-02-28'
        invalid=inspect_fact(x,self.routes)['invalid']
        self.assertEqual(invalid['blank_required_cells'],1)
        self.assertEqual(invalid['delivery_before_purchase'],1)

    def test_missing_carrier_date_must_be_labelled_unknown(self):
        x=self.clean.copy(); x.loc[0,'Carrier Date']=''
        invalid=inspect_fact(x,self.routes)['invalid']
        self.assertEqual(invalid['carrier_date_blank_without_known_cause'],1)
        x.loc[0,'Delay Cause']='Unknown'
        result=inspect_fact(x,self.routes)
        self.assertEqual(result['invalid']['carrier_date_blank_without_known_cause'],0)
        self.assertEqual(result['review_and_outlier_flags']['blank_carrier_dates_retained'],1)

    def test_filter_sql_composes_and_handles_empty_status_and_causes(self):
        with sqlite3.connect(':memory:') as db:
            db.execute('CREATE TABLE fact (month TEXT, seller TEXT, customer TEXT, status TEXT, cause TEXT, handoff_days INTEGER)')
            db.executemany('INSERT INTO fact VALUES (?,?,?,?,?,?)',[
                ('2018-03','SP','RJ','Late','Both',2),('2018-03','SP','RJ','On time','On time',0),
                ('2018-04','SP','RJ','Late','Transit only',0),('2018-03','SP','SP','On time','On time',0),
            ])
            self.assertEqual(query_kpis(db,{}),(4,2))
            self.assertEqual(query_kpis(db,{'month':'2018-03','seller':'SP','customer':'RJ'}),(2,1))
            self.assertEqual(query_kpis(db,{'status':'On time'}),(2,0))
            self.assertEqual(query_kpis(db,{'seller':'RR'}),(0,0))
            self.assertEqual(query_kpis(db,{'handoff_late':True}),(1,1))
            self.assertEqual(query_kpis(db,{'seller_cause':True}),(1,1))
            self.assertEqual(query_kpis(db,{'transit_cause':True}),(2,2))

    def test_published_quality_audit_and_filter_cases(self):
        j=json.loads((ROOT/'powerbi'/'v2'/'quality_report.json').read_text())
        self.assertEqual(j['rows'],96203)
        self.assertEqual(j['replay']['mismatched_cells'],0)
        self.assertEqual(j['replay']['actual_cells'],3847)
        self.assertEqual(j['replay']['route_cause_mismatches'],0)
        self.assertTrue(all(v==0 for v in j['invalid'].values()))
        self.assertEqual({v['name']:(v['orders'],v['late']) for v in j['replay']['cases']},
                         {n:t for n,(_,t) in CASES.items()})
        self.assertTrue(all(v['pass'] for v in j['replay']['cases']))
        flags=j['review_and_outlier_flags']
        self.assertEqual((flags['blank_review_scores'],flags['blank_carrier_dates_retained']),(643,1))
        self.assertEqual((flags['carrier_before_purchase_retained'],flags['delivery_before_carrier_retained']),(2,16))

if __name__=='__main__': unittest.main()
