"""Validate the local order-grain input & reconcile it against public KPI fixtures.

Run offline against the prepared v2 CSV; only aggregate QC is written. This does
not execute DAX or drive slicers inside Power BI Desktop.
"""
import argparse
import json
from pathlib import Path
import sqlite3
import pandas as pd
from src.build_powerbi_data import HEADER

ROOT=Path(__file__).resolve().parents[1]
DATES=('Purchase Date','Estimated Date','Delivery Date')
START, STOP='2017-01-01','2018-09-01'


def inspect_fact(frame,allowed_routes):
    if list(frame.columns)!=HEADER:
        raise ValueError('Input must have the exact nine Power BI fact columns in order')
    x=frame.astype('string').fillna('')
    missing={k:int(x[k].str.strip().eq('').sum()) for k in HEADER}
    dates={k:pd.to_datetime(x[k].where(x[k].str.fullmatch(r'\d{4}-\d{2}-\d{2}')),format='%Y-%m-%d',errors='coerce') for k in DATES}
    purchase,estimate,delivery=(dates[k] for k in DATES)
    elapsed=(delivery-purchase).dt.days
    delta=(delivery-estimate).dt.days
    def integer(key):return pd.to_numeric(x[key].where(x[key].str.fullmatch(r'-?\d+')),errors='coerce')
    elapsed_given,delta_given=map(integer,('Delivery Days','Days vs Estimate'))
    expected=pd.Series('On time',index=x.index).mask(delta.gt(0),'Late')
    invalid={
        'blank_required_cells':sum(v for k,v in missing.items() if k!='Review Score'),
        'bad_synthetic_order_keys':int((~x['Order Key'].str.fullmatch(r'OL[0-9]{6}')|x['Order Key'].eq('OL000000')).sum()),
        'duplicate_order_key_rows':int(x['Order Key'].duplicated(keep=False).sum()),
        'impossible_or_non_iso_required_dates':sum(int(s.isna().sum()) for s in dates.values()),
        'purchase_outside_window':int((purchase.notna() & (~purchase.ge(START)|~purchase.lt(STOP))).sum()),
        'estimate_before_purchase':int(estimate.lt(purchase).sum()),
        'delivery_before_purchase':int(delivery.lt(purchase).sum()),
        'unknown_route_keys':int((~x['Route Key'].isin(allowed_routes)).sum()),
        'unknown_delivery_statuses':int((~x['Delivery Status'].isin(['On time','Late'])).sum()),
        'delivery_status_mismatches':int((delta.notna() & x['Delivery Status'].ne(expected)).sum()),
        'delivery_days_mismatches':int((elapsed_given.isna() | (elapsed.notna() & elapsed_given.ne(elapsed))).sum()),
        'days_vs_estimate_mismatches':int((delta_given.isna() | (delta.notna() & delta_given.ne(delta))).sum()),
        'review_scores_outside_allowed_values':int((x['Review Score'].ne('') & ~x['Review Score'].isin(list('12345'))).sum()),
    }
    flagged={
        'delivery_over_90_days_retained':int(elapsed.gt(90).sum()),
        'more_than_30_days_past_estimate_retained':int(delta.gt(30).sum()),
        'max_calendar_delivery_days': None if elapsed.isna().all() else int(elapsed.max()),
        'unassigned_origin_retained':int(x['Route Key'].str.startswith('Unassigned|').sum()),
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
    'Empty intersection (Jan 2017, seller RR, customer SP)':({'month':'2017-01','seller':'RR','customer':'SP'},(0,0)),
}


def query_kpis(db,filters):
    clauses={'seller':'seller = ?','customer':'customer = ?','month':'month = ?',
             'lo':'month >= ?','hi':'month <= ?','status':'status = ?'}
    exprs=[clauses[k] for k in filters]
    query='SELECT COUNT(*), COALESCE(SUM(CASE WHEN status = \'Late\' THEN 1 ELSE 0 END),0) FROM fact'
    return db.execute(query+(' WHERE '+' AND '.join(exprs) if exprs else ''),list(filters.values())).fetchone()


def replay_rollups(frame,cube):
    r=frame['Route Key'].str.split('|',n=1,regex=False,expand=True)
    records=zip(frame['Purchase Date'].str[:7],r[0],r[1],frame['Delivery Status'])
    with sqlite3.connect(':memory:') as db:
        db.execute('CREATE TABLE fact (month TEXT, seller TEXT, customer TEXT, status TEXT)')
        db.executemany('INSERT INTO fact VALUES (?,?,?,?)',records)
        rolled=db.execute('SELECT month, seller, customer, COUNT(*), SUM(status=\'Late\') FROM fact GROUP BY 1,2,3').fetchall()
        expected={tuple(row) for row in cube['rows']}
        difference=set(rolled)^expected
        cases=[]
        for name,(filters,target) in CASES.items():
            orders,late=query_kpis(db,filters)
            cases.append({'name':name,'filters':filters,'orders':orders,'late':late,'late_rate':late/orders if orders else None,'pass':(orders,late)==target,
                          'expected_orders':target[0],'expected_late':target[1]})
        return {'actual_cells':len(rolled),'fixture_cells':len(expected),'mismatched_cells':len(difference),'cases':cases}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--fact',type=Path,default=Path('raw/olist_powerbi_orders.csv'))
    p.add_argument('--out',type=Path,default=Path('powerbi/v2/quality_report.json'))
    a=p.parse_args();frame=pd.read_csv(a.fact,dtype=str,keep_default_na=False)
    cube=json.loads((ROOT/'docs'/'data.json').read_text());routes={f'{r[1]}|{r[2]}' for r in cube['rows']}
    quality=inspect_fact(frame,routes)
    if any(quality['invalid'].values()):
        raise ValueError('Invalid fact rows: '+json.dumps(quality['invalid']))
    quality['replay']=replay_rollups(frame,cube)
    quality['validation_scope']='Independent file, cohort and SQL filter checks; not Power BI Desktop/DAX execution.'
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(quality,indent=2)+'\n',encoding='utf-8')
    if quality['replay']['mismatched_cells'] or not all(c['pass'] for c in quality['replay']['cases']):
        raise ValueError('A rollup or filter fixture did not reconcile; see '+str(a.out))
    print(f'{len(frame):,} order records, {quality["replay"]["actual_cells"]:,} route/month cells, {len(CASES)} filter scenarios: passed')

if __name__=='__main__': main()
