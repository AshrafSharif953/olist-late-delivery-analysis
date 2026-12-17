"""Reproduce the Olist portfolio case from the five original Kaggle CSVs."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import numpy as np
import pandas as pd

START, STOP = '2017-01-01', '2018-09-01'
FILES = ('orders', 'customers', 'order_items', 'sellers', 'order_reviews')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_tables(data):
    hashes, tables = {}, {}
    for name in FILES:
        path = data / f'olist_{name}_dataset.csv'
        with path.open('rb') as stream:
            hashes[name] = hashlib.sha256(stream.read()).hexdigest()
        # Deliberately exclude free-text reviews and personal identifiers not needed here.
        usecols = {
            'orders': ['order_id', 'customer_id', 'order_status', 'order_purchase_timestamp',
                       'order_delivered_customer_date', 'order_estimated_delivery_date'],
            'customers': ['customer_id', 'customer_state'],
            'order_items': ['order_id', 'order_item_id', 'seller_id'],
            'sellers': ['seller_id', 'seller_state'],
            'order_reviews': ['review_id', 'order_id', 'review_score',
                              'review_creation_date', 'review_answer_timestamp'],
        }[name]
        tables[name] = pd.read_csv(path, usecols=usecols)
    return tables, hashes


def parse(df, *columns):
    for col in columns:
        converted = pd.to_datetime(df[col], format='%Y-%m-%d %H:%M:%S', errors='coerce')
        require(not (df[col].notna() & converted.isna()).any(), f'Unparseable dates: {col}')
        df[col] = converted


def validated(df, keys):
    require(not df[keys].isna().any().any(), f'Null key: {keys}')
    require(not df.duplicated(keys).any(), f'Duplicate key: {keys}')


def make_cohort(tables):
    orders, customers, items, sellers, reviews = (tables[n].copy() for n in FILES)
    for df, keys in ((orders,['order_id']), (customers,['customer_id']),
                     (items,['order_id','order_item_id']), (sellers,['seller_id'])):
        validated(df, keys)
    for child, parent, key in ((orders,customers,'customer_id'), (items,orders,'order_id'),
                               (items,sellers,'seller_id'), (reviews,orders,'order_id')):
        require(child[key].notna().all() and child[key].isin(parent[key]).all(), f'Unmatched foreign key: {key}')
    states = set('AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO'.split())
    for df,col in ((customers,'customer_state'),(sellers,'seller_state')):
        require(df[col].isin(states).all(), f'Unknown state: {col}')
    orders = orders.merge(customers, on='customer_id', validate='many_to_one')
    parse(orders, 'order_purchase_timestamp', 'order_delivered_customer_date', 'order_estimated_delivery_date')
    cols = {'order_purchase_timestamp':'purchase', 'order_delivered_customer_date':'delivered',
            'order_estimated_delivery_date':'estimate'}
    orders = orders.rename(columns=cols)
    audit = [{'stage':'Source order rows','kept':len(orders),'removed':0}]
    for name, mask in [
        ('Purchase in January 2017 through August 2018', orders.purchase.ge(START) & orders.purchase.lt(STOP)),
        ('Recorded as delivered', orders.order_status.eq('delivered')),
        ('Actual and estimated delivery dates present', orders.delivered.notna() & orders.estimate.notna()),
        ('Valid chronology at the metric grain', orders.delivered.ge(orders.purchase) & orders.estimate.dt.normalize().ge(orders.purchase.dt.normalize())),
    ]:
        keep = orders.loc[mask.reindex(orders.index)]
        audit.append({'stage':name,'kept':len(keep),'removed':len(orders)-len(keep)})
        orders = keep
    orders = orders.assign(
        month=orders.purchase.dt.to_period('M').astype(str),
        quarter=orders.purchase.dt.to_period('Q').astype(str),
        transit_days=(orders.delivered.dt.normalize()-orders.purchase.dt.normalize()).dt.days,
        delay_days=(orders.delivered.dt.normalize()-orders.estimate.dt.normalize()).dt.days,
    )
    # Group items first: different sellers in the same state still yield one state corridor.
    origins = items.merge(sellers, on='seller_id', validate='many_to_one').groupby('order_id').seller_state.agg(['nunique','first'])
    orders = orders.merge(origins, on='order_id', how='left',validate='one_to_one')
    orders = orders.rename(columns={'nunique':'origin_states','first':'seller_state'})
    orders.loc[orders.origin_states.ne(1),'seller_state'] = pd.NA
    orders['geo'] = np.select([orders.seller_state.isna(),orders.seller_state.fillna('').eq(orders.customer_state)],
                              ['Ambiguous','Intrastate'],default='Interstate')
    parse(reviews,'review_creation_date','review_answer_timestamp')
    require(reviews.review_score.isin(range(1,6)).all(), 'Out-of-range review score')
    require(reviews[['review_id','review_answer_timestamp']].notna().all().all(), 'Missing review choice key')
    review_counts = reviews.groupby('order_id').size()
    ties = int(reviews.duplicated(['order_id','review_answer_timestamp'],keep=False).sum())
    reviews = reviews.sort_values(['review_answer_timestamp','review_id','review_score','review_creation_date'],kind='stable')
    recent = reviews.drop_duplicates('order_id',keep='last').set_index('order_id')
    earliest = reviews.drop_duplicates('order_id',keep='first').set_index('order_id')
    orders = orders.join(recent[['review_score','review_answer_timestamp']],on='order_id',validate='one_to_one')
    orders = orders.join(earliest[['review_score']].rename(columns={'review_score':'first_score'}),on='order_id',validate='one_to_one')
    validated(orders,['order_id'])
    other = dict(raw_rows={key:len(val) for key,val in tables.items()},
                 source_orders_multiple_reviews=int(review_counts.gt(1).sum()),
                 source_review_rows_sharing_order_and_answer_time=ties,
                 chosen_review_dropped_rows=int(len(reviews)-len(recent)),
                 order_without_item=int(orders.origin_states.isna().sum()),
                 order_with_multiple_origin_states=int(orders.origin_states.gt(1).sum()),
                 same_estimated_day=int(orders.delay_days.eq(0).sum()),
                 same_estimated_day_delivered_after_midnight=int((orders.delay_days.eq(0)&orders.delivered.ne(orders.delivered.dt.normalize())).sum()))
    return orders, pd.DataFrame(audit), other


def standardize(df, keys, min_arm=10):
    """Same mix of overlapping strata for both groups; weights = pooled stratum n."""
    summary = df.groupby([*keys,'late'], observed=True).bad.agg(['size','mean']).unstack('late')
    if not all(key in summary for key in [('size',False),('size',True)]):
        raise ValueError('No overlapping review groups')
    valid = summary[(summary[('size',False)]>=min_arm)&(summary[('size',True)]>=min_arm)]
    require(len(valid)>0,'No cells pass minimum arm size')
    weights = valid[('size',False)] + valid[('size',True)]
    no, yes = [float(np.average(valid[('mean',flag)],weights=weights)) for flag in [False,True]]
    return dict(cells=len(valid), retained=int(weights.sum()),
                retained_on_time=int(valid[('size',False)].sum()),retained_late=int(valid[('size',True)].sum()),
                on_time_rate=no, late_rate=yes,gap_pp=100*(yes-no))


def analyze(orders, audit, extra, out):
    orders = orders.assign(late=orders.delay_days.gt(0), reviewed=orders.review_score.notna())
    routes = orders[orders.geo.ne('Ambiguous')].groupby(['seller_state','customer_state']).late.agg(orders='size',late_orders='sum').reset_index()
    routes['late_rate'] = routes.late_orders/routes.orders
    # Historical triage benchmark only; routes have different mix and this is not a forecast.
    route_orders, route_late = routes.orders.sum(), routes.late_orders.sum()
    routes['share_of_assigned_orders'] = routes.orders / route_orders
    routes['share_of_assigned_late'] = routes.late_orders / route_late
    routes['expected_late_at_assigned_rate'] = routes.orders * route_late / route_orders
    routes['late_above_assigned_benchmark'] = routes.late_orders - routes.expected_late_at_assigned_rate
    routes['late_rate_vs_assigned_pp'] = 100 * (routes.late_rate - route_late / route_orders)
    routes['corridor'] = routes.seller_state+' to '+routes.customer_state
    routes = routes.sort_values(['late_orders','orders','corridor'],ascending=[False,False,True]).reset_index(drop=True)
    months = orders.groupby('month').late.agg(orders='size',late_orders='sum').reset_index()
    months['late_rate'] = months.late_orders/months.orders
    ratings = orders[orders.reviewed].copy()
    ratings['bad'] = ratings.review_score.le(2)
    ratings['band'] = pd.cut(ratings.transit_days,[-1,3,7,14,21,30,np.inf],labels=['0-3','4-7','8-14','15-21','22-30','31+'])
    bands = ratings.groupby(['band','late'],observed=True).bad.agg(n='size',low='sum',rate='mean').reset_index()
    ratings_table = ratings.groupby('late').bad.agg(n='size', low='sum', rate='mean').reset_index()
    settings = [
        ('Exact days', ratings, ['transit_days'], 20),
        ('Exact days + quarter', ratings, ['transit_days','quarter'], 10),
        ('Exact days + quarter + geography', ratings[ratings.geo.ne('Ambiguous')], ['transit_days','quarter','geo'], 10),
        ('Allow one day of grace', ratings.assign(late=ratings.delay_days.gt(1)), ['transit_days','quarter'], 10),
        ('Only reviews answered after delivery', ratings[ratings.review_answer_timestamp.ge(ratings.delivered)], ['transit_days','quarter'], 10),
        ('Earliest review instead of latest', ratings.assign(bad=ratings.first_score.le(2)), ['transit_days','quarter'], 10),
    ]
    sensitivity = pd.DataFrame([dict(specification=name,input_reviews=len(df),min_per_arm=n,**standardize(df,keys,n)) for name,df,keys,n in settings])
    # Fix both the common-support cells and their weights. This lets timing selection,
    # rather than a change in the target duration/quarter mix, explain any gap change.
    keys = ['transit_days','quarter']
    post = ratings[ratings.review_answer_timestamp.ge(ratings.delivered)]
    post_tab = post.groupby([*keys,'late']).bad.agg(['size','mean']).unstack('late')
    fixed = post_tab[(post_tab[('size',False)]>=10)&(post_tab[('size',True)]>=10)]
    weight = fixed[('size',False)]+fixed[('size',True)]
    all_tab = ratings.groupby([*keys,'late']).bad.agg(['size','mean']).unstack('late').loc[fixed.index]
    pool_on,pool_late = [float(np.average(all_tab[('mean',v)],weights=weight)) for v in [False,True]]
    sensitivity.loc[len(sensitivity)] = [
        'All review timings on post-delivery support',len(ratings),10,len(fixed),
        int(all_tab[('size',False)].sum()+all_tab[('size',True)].sum()),
        int(all_tab[('size',False)].sum()),int(all_tab[('size',True)].sum()),
        pool_on,pool_late,100*(pool_late-pool_on)
    ]
    before = ratings.review_answer_timestamp.lt(ratings.delivered)
    after_due = ratings.review_answer_timestamp.ge(ratings.estimate.dt.normalize()+pd.Timedelta(days=1))
    timing = ratings.assign(before_delivery=before,after_due_day=after_due).groupby(
        ['late','before_delivery','after_due_day']).bad.agg(n='size',low='sum',rate='mean').reset_index()
    # A pre-delivery answer after the estimated day is logically impossible for an
    # on-time order. A between-status comparison in that cell has no support.
    require(not ((~ratings.late)&before&after_due).any(),'Calendar logic contradicted')
    late_before = ratings.loc[ratings.late&before].assign(late=after_due[ratings.late&before])
    late_overlap = late_before.groupby(['transit_days','quarter','late']).size().unstack('late',fill_value=0)
    timing_cells = {str(arm):int(late_overlap.ge(arm).all(axis=1).sum()) for arm in [1,5,10]}
    # Wilson intervals describe a simple binomial reference, not clustered variance.
    z=1.959963984540054
    n=months.orders
    prop=months.late_rate
    center=(prop+z*z/(2*n))/(1+z*z/n)
    half=z*np.sqrt(prop*(1-prop)/n+z*z/(4*n*n))/(1+z*z/n)
    months['wilson_low'],months['wilson_high']=center-half,center+half
    meta = {**extra,'total_delivered':len(orders),'total_late':int(orders.late.sum()),
            'total_route_orders':int(routes.orders.sum()),'total_route_late':int(routes.late_orders.sum()),
            'reviews_before_delivery':int(before.sum()),'reviews_before_delivery_on_time':int((before&~ratings.late).sum()),
            'reviews_before_delivery_late':int((before&ratings.late).sum()),
            'late_reviews_before_end_of_estimated_day':int((ratings.late&~after_due).sum()),
            'late_pre_delivery_timing_comparison_overlap_cells':timing_cells,
            'review_coverage_on_time':float(orders.loc[~orders.late,'reviewed'].mean()),
            'review_coverage_late':float(orders.loc[orders.late,'reviewed'].mean()),
            'median_transit_on_time':float(orders.loc[~orders.late,'transit_days'].median()),
            'median_transit_late':float(orders.loc[orders.late,'transit_days'].median()),
            'max_transit_days':int(orders.transit_days.max()),
            'top_5_route_share_of_late':float(routes.head(5).late_orders.sum()/routes.late_orders.sum()),
            'top_5_route_share_of_volume':float(routes.head(5).orders.sum()/routes.orders.sum())}
    with sqlite3.connect(':memory:') as db:
        orders[['order_id','delay_days','seller_state','customer_state','review_score']].to_sql('orders',db,index=False)
        sql = Path(__file__).resolve().parents[1]/'sql'/'reconcile.sql'
        db.executescript(sql.read_text(encoding='utf-8'))
        sql_kpis = db.execute('SELECT * FROM reconciled_kpis').fetchone()
        expected = (len(orders), len(orders), meta['total_late'], meta['total_route_orders'],
                    meta['total_route_late'], len(ratings), int(ratings.bad.sum()))
        require(sql_kpis == expected, f'SQL reconciliation failed: {sql_kpis} != {expected}')
    out.mkdir(parents=True,exist_ok=True)
    for key, table in dict(audit=audit,routes=routes,monthly=months,rating_bands=bands,ratings=ratings_table,sensitivity=sensitivity,review_timing=timing).items():
        table.to_csv(out/f'{key}.csv',index=False)
    (out/'summary.json').write_text(json.dumps(meta,indent=2)+'\n')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data',type=Path,default=Path('raw'))
    p.add_argument('--out',type=Path,default=Path('output'))
    p.add_argument('--allow-source-changes',action='store_true')
    a=p.parse_args()
    tables, hashes=read_tables(a.data)
    manifest=Path(__file__).resolve().parents[1]/'data_manifest.json'
    if not a.allow_source_changes:
        require(hashes==json.loads(manifest.read_text()),'Source hashes differ. Inspect the dataset before using --allow-source-changes.')
    orders,audit,extra=make_cohort(tables)
    analyze(orders,audit,{**extra, 'input_sha256':hashes},a.out)

if __name__=='__main__':
    main()
