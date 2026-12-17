"""Validate the local order-grain input and reconcile it against the public KPI fixtures.

Run offline against the prepared v2 CSV; only aggregate QC is written. This does not
execute DAX or drive slicers inside Power BI Desktop.
"""
import argparse
import json
from pathlib import Path
import sqlite3
import numpy as np
import pandas as pd
from src.build_powerbi_data import HEADER

ROOT=Path(__file__).resolve().parents[1]
DATES=('Purchase Date','Estimated Date','Delivery Date','Carrier Date','Shipping Limit Date')
START, STOP='2017-01-01','2018-09-01'
CAUSES=['On time','Transit only','Seller handoff only','Both','Unknown']


def inspect_fact(frame,allowed_routes):
    if list(frame.columns)!=HEADER:
        raise ValueError('Input must have the exact thirteen Power BI fact columns in order')
    x=frame.astype('string').fillna('')
    required=[k for k in HEADER if k not in ('Review Score','Carrier Date','Shipping Limit Date','Handoff Delay Days')]
    missing={k:int(x[k].str.strip().eq('').sum()) for k in HEADER}
    dates={k:pd.to_datetime(x[k].where(x[k].str.fullmatch(r'\d{4}-\d{2}-\d{2}')),format='%Y-%m-%d',errors='coerce') for k in DATES}
    purchase,estimate,delivery,carrier,limit=(dates[k] for k in DATES)
    elapsed=(delivery-purchase).dt.days
    delta=(delivery-estimate).dt.days
    handoff=(carrier-limit).dt.days
    window=(estimate-limit).dt.days
    transit=(delivery-carrier).dt.days
    def integer(key):return pd.to_numeric(x[key].where(x[key].str.fullmatch(r'-?\d+')),errors='coerce')
    elapsed_given,delta_given,handoff_given=map(integer,('Delivery Days','Days vs Estimate','Handoff Delay Days'))
    late=delta.gt(0)
    expected_status=pd.Series('On time',index=x.index).mask(late,'Late')
    expected_cause=pd.Series(np.select(
        [carrier.isna(), ~late.fillna(False), handoff.le(0).fillna(False), transit.gt(window).fillna(False)],
        ['Unknown','On time','Transit only','Both'],default='Seller handoff only'),index=x.index)
    invalid={
        'blank_required_cells':sum(v for k,v in missing.items() if k in required),
        'bad_synthetic_order_keys':int((~x['Order Key'].str.fullmatch(r'OL[0-9]{6}')|x['Order Key'].eq('OL000000')).sum()),
        'duplicate_order_key_rows':int(x['Order Key'].duplicated(keep=False).sum()),
        'impossible_or_non_iso_required_dates':sum(int(dates[k].isna().sum()) for k in ('Purchase Date','Estimated Date','Delivery Date')),
        'carrier_date_blank_without_known_cause':int((carrier.isna() & x['Delay Cause'].ne('Unknown')).sum()),
        'unknown_cause_with_carrier_date':int((carrier.notna() & x['Delay Cause'].eq('Unknown')).sum()),
        'shipping_limit_blank_but_carrier_present':int((limit.isna() & carrier.notna()).sum()),
        'purchase_outside_window':int((purchase.notna() & (~purchase.ge(START)|~purchase.lt(STOP))).sum()),
        'estimate_before_purchase':int(estimate.lt(purchase).sum()),
        'delivery_before_purchase':int(delivery.lt(purchase).sum()),
        'unknown_route_keys':int((~x['Route Key'].isin(allowed_routes)).sum()),
        'unknown_delivery_statuses':int((~x['Delivery Status'].isin(['On time','Late'])).sum()),
        'unknown_delay_causes':int((~x['Delay Cause'].isin(CAUSES)).sum()),
        'delivery_status_mismatches':int((delta.notna() & x['Delivery Status'].ne(expected_status)).sum()),
        'delay_cause_mismatches':int(x['Delay Cause'].ne(expected_cause).sum()),
        'delivery_days_mismatches':int((elapsed_given.isna() | (elapsed.notna() & elapsed_given.ne(elapsed))).sum()),
        'days_vs_estimate_mismatches':int((delta_given.isna() | (delta.notna() & delta_given.ne(delta))).sum()),
        'handoff_delay_mismatches':int(((carrier.notna() & handoff_given.isna()) |
            (carrier.notna() & handoff.notna() & handoff_given.ne(handoff)) |
            (carrier.isna() & handoff_given.notna())).sum()),
        'review_scores_outside_allowed_values':int((x['Review Score'].ne('') & ~x['Review Score'].isin(list('12345'))).sum()),
    }
    flagged={
        'delivery_over_90_days_retained':int(elapsed.gt(90).sum()),
        'more_than_30_days_past_estimate_retained':int(delta.gt(30).sum()),
        'max_calendar_delivery_days': None if elapsed.isna().all() else int(elapsed.max()),
        'unassigned_origin_retained':int(x['Route Key'].str.startswith('Unassigned|').sum()),
        'blank_review_scores':missing['Review Score'],
        'blank_carrier_dates_retained':missing['Carrier Date'],
        'shipping_limit_after_estimate_retained':int(window.lt(0).sum()),
        'handoff_after_deadline_retained':int(handoff.gt(0).sum()),
        'late_orders_with_unknown_handoff':int((late.fillna(False) & carrier.isna()).sum()),
        'carrier_before_purchase_retained':int(carrier.lt(purchase).sum()),
        'delivery_before_carrier_retained':int(delivery.lt(carrier).sum()),
    }
    return {'rows':len(x),'missing_by_column':missing,'invalid':invalid,'review_and_outlier_flags':flagged}

# Named fixtures; query arguments are bounded expected month/state/status strings.
CASES={
    'All delivered':({},(96203,6531)),
    'Seller SP and customer RJ':({'seller':'SP','customer':'RJ'},(8111,1152)),
    'March 2018 purchases':({'month':'2018-03'},(7003,1328)),
    'March 2018 and SP to RJ':({'month':'2018-03','seller':'SP','customer':'RJ'},(588,248)),
    'Jan-Aug 2017':({'lo':'2017-01','hi':'2017-08'},(21997,769)),
    'Jan-Aug 2018':({'lo':'2018-01','hi':'2018-08'},(52777,4078)),
    'Unassigned seller state':({'seller':'Unassigned'},(507,3)),
    'On-time status only':({'status':'On time'},(89672,0)),
    'Late status only':({'status':'Late'},(6531,6531)),
    'Orders handed off after the deadline':({'handoff_late':True},(5447,1457)),
    'Seller-attributable late orders':({'seller_cause':True},(1457,1457)),
    'Transit-attributable late orders':({'transit_cause':True},(5708,5708)),
    'Empty intersection (Jan 2017, seller RR, customer SP)':({'month':'2017-01','seller':'RR','customer':'SP'},(0,0)),
}
CLAUSES={'seller':'seller = ?','customer':'customer = ?','month':'month = ?',
         'lo':'month >= ?','hi':'month <= ?','status':'status = ?',
         'handoff_late':'handoff_days > 0',
         'seller_cause':"cause IN ('Seller handoff only','Both')",
         'transit_cause':"cause IN ('Transit only','Both')"}


def query_kpis(db,filters):
    clauses,values=[],[]
    for key,value in filters.items():
        clauses.append(CLAUSES[key])
        if '?' in CLAUSES[key]:values.append(value)
    query="SELECT COUNT(*), COALESCE(SUM(CASE WHEN status = 'Late' THEN 1 ELSE 0 END),0) FROM fact"
    return db.execute(query+(' WHERE '+' AND '.join(clauses) if clauses else ''),values).fetchone()


def replay_rollups(frame,cube,causes):
    r=frame['Route Key'].str.split('|',n=1,regex=False,expand=True)
    records=zip(frame['Purchase Date'].str[:7],r[0],r[1],frame['Delivery Status'],frame['Delay Cause'],
                pd.to_numeric(frame['Handoff Delay Days'].replace('',None),errors='coerce'))
    with sqlite3.connect(':memory:') as db:
        db.execute('CREATE TABLE fact (month TEXT, seller TEXT, customer TEXT, status TEXT, cause TEXT, handoff_days INTEGER)')
        db.executemany('INSERT INTO fact VALUES (?,?,?,?,?,?)',records)
        rolled=db.execute("SELECT month, seller, customer, COUNT(*), SUM(status='Late') FROM fact GROUP BY 1,2,3").fetchall()
        expected={tuple(row[:5]) for row in cube['rows']}
        difference=set(rolled)^expected
        by_route=db.execute("""SELECT seller, customer,
                SUM(cause IN ('Seller handoff only','Both')), SUM(cause IN ('Transit only','Both'))
                FROM fact GROUP BY 1,2""").fetchall()
        published={(row.seller_state,row.customer_state):(int(row.seller_attributable),int(row.transit_attributable))
                   for row in causes.itertuples()}
        cause_difference=set((s,c,a,b) for s,c,a,b in by_route)^set((s,c,*v) for (s,c),v in published.items())
        cases=[]
        for name,(filters,target) in CASES.items():
            orders,late=query_kpis(db,filters)
            cases.append({'name':name,'filters':{k:str(v) for k,v in filters.items()},'orders':orders,'late':late,
                          'late_rate':late/orders if orders else None,'pass':(orders,late)==target,
                          'expected_orders':target[0],'expected_late':target[1]})
        return {'actual_cells':len(rolled),'fixture_cells':len(expected),'mismatched_cells':len(difference),
                'route_cause_cells':len(by_route),'route_cause_mismatches':len(cause_difference),'cases':cases}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--fact',type=Path,default=Path('raw/olist_powerbi_orders.csv'))
    p.add_argument('--out',type=Path,default=Path('powerbi/v2/quality_report.json'))
    a=p.parse_args();frame=pd.read_csv(a.fact,dtype=str,keep_default_na=False)
    cube=json.loads((ROOT/'docs'/'data.json').read_text());routes={f'{r[1]}|{r[2]}' for r in cube['rows']}
    quality=inspect_fact(frame,routes)
    if any(quality['invalid'].values()):
        raise ValueError('Invalid fact rows: '+json.dumps(quality['invalid']))
    quality['replay']=replay_rollups(frame,cube,pd.read_csv(ROOT/'output'/'delay_causes.csv'))
    quality['validation_scope']=('Independent file, cohort and SQL filter checks; not Power BI Desktop/DAX execution. '
                                 'Cause attribution uses the stated handoff counterfactual, not a causal claim. '
                                 'Cost scenarios are illustrative assumptions, not company figures or savings.')
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(quality,indent=2)+'\n',encoding='utf-8')
    bad=quality['replay']['mismatched_cells'] or quality['replay']['route_cause_mismatches'] or not all(c['pass'] for c in quality['replay']['cases'])
    if bad: raise ValueError('A rollup, cause table or filter fixture did not reconcile; see '+str(a.out))
    print(f'{len(frame):,} order records, {quality["replay"]["actual_cells"]:,} route/month cells, '
          f'{quality["replay"]["route_cause_cells"]:,} route cause cells, {len(CASES)} filter scenarios: passed')

if __name__=='__main__': main()
