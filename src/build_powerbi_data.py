"""Build the local order-grain Power BI input from the five pinned Olist CSVs.

Run locally; don't add the output CSV to a public repository. The published
PBIP imports this file using its pOrdersCsvPath Power Query parameter.
"""
import argparse
import hashlib
import json
from pathlib import Path
import pandas as pd
from src.analyze import make_cohort, read_tables, require

ROOT = Path(__file__).resolve().parents[1]
HEADER = ['Order Key','Purchase Date','Estimated Date','Delivery Date','Route Key',
          'Delivery Status','Delivery Days','Days vs Estimate','Review Score',
          'Carrier Date','Shipping Limit Date','Handoff Delay Days','Delay Cause']


def make_fact(data):
    tables, hashes = read_tables(data)
    require(hashes == json.loads((ROOT/'data_manifest.json').read_text()), 'Unrecognized input snapshot')
    orders, _, _ = make_cohort(tables)
    orders = orders.sort_values('order_id',kind='stable').reset_index(drop=True)
    fact = pd.DataFrame({
        'Order Key': [f'OL{i:06d}' for i in range(1,len(orders)+1)],
        'Purchase Date': orders.purchase.dt.strftime('%Y-%m-%d'),
        'Estimated Date': orders.estimate.dt.strftime('%Y-%m-%d'),
        'Delivery Date': orders.delivered.dt.strftime('%Y-%m-%d'),
        'Route Key': orders.seller_state.fillna('Unassigned')+'|'+orders.customer_state,
        'Delivery Status': orders.delay_days.gt(0).map({True:'Late',False:'On time'}),
        'Delivery Days': orders.transit_days,
        'Days vs Estimate': orders.delay_days,
        'Review Score': orders.review_score.astype('Int64'),
        'Carrier Date': orders.carrier.dt.strftime('%Y-%m-%d'),
        'Shipping Limit Date': orders.handoff_limit.dt.strftime('%Y-%m-%d'),
        'Handoff Delay Days': orders.handoff_days.astype('Int64'),
        'Delay Cause': orders.delay_cause,
    })
    require(list(fact.columns)==HEADER and fact['Order Key'].is_unique,'Fact grain invalid')
    meta=json.loads((ROOT/'output'/'summary.json').read_text())
    late=fact['Delivery Status'].eq('Late')
    assigned=~fact['Route Key'].str.startswith('Unassigned|')
    require(len(fact)==meta['total_delivered'] and int(late.sum())==meta['total_late'],'Fact cohort differs from report')
    require(int(assigned.sum())==meta['total_route_orders'] and int((assigned&late).sum())==meta['total_route_late'],'Assigned cohort differs from report')
    routes=fact.groupby('Route Key')['Delivery Status'].agg(orders='size',late=lambda x:x.eq('Late').sum())
    require(tuple(routes.loc['SP|RJ'])==(8111,1152),'Known route check failed')
    require(fact['Delay Cause'].value_counts().to_dict()==meta['delay_cause_counts'],'Delay-cause counts differ from the analysis outputs')
    priority=fact[fact['Route Key'].eq('SP|RJ')&fact['Delivery Status'].eq('Late')]
    require(int(priority['Delay Cause'].isin(['Seller handoff only','Both']).sum())==meta['sp_rj_seller_attributable'],'Route seller attribution differs')
    require(int(priority['Delay Cause'].isin(['Transit only','Both']).sum())==meta['sp_rj_transit_attributable'],'Route transit attribution differs')
    return fact


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data',type=Path,default=Path('raw'))
    p.add_argument('--out',type=Path,default=Path('raw/olist_powerbi_orders.csv'))
    a=p.parse_args();fact=make_fact(a.data);a.out.parent.mkdir(parents=True,exist_ok=True)
    fact.to_csv(a.out,index=False,lineterminator='\n')
    with a.out.open('rb') as stream: fingerprint=hashlib.sha256(stream.read()).hexdigest()
    print(json.dumps({'rows':len(fact),'late':int(fact['Delivery Status'].eq('Late').sum()),'sha256':fingerprint,'path':str(a.out)}))

if __name__=='__main__': main()
