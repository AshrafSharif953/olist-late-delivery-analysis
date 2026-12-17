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
                       'order_delivered_carrier_date', 'order_delivered_customer_date',
                       'order_estimated_delivery_date'],
            'customers': ['customer_id', 'customer_state'],
            'order_items': ['order_id', 'order_item_id', 'seller_id', 'shipping_limit_date'],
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
    parse(orders, 'order_purchase_timestamp', 'order_delivered_carrier_date',
          'order_delivered_customer_date', 'order_estimated_delivery_date')
    cols = {'order_purchase_timestamp':'purchase', 'order_delivered_carrier_date':'carrier',
            'order_delivered_customer_date':'delivered',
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
    # One shipping deadline per order: the earliest item limit (strictest reading). The
    # alternative (latest item limit) is reported as a sensitivity check in the outputs.
    parse(items, 'shipping_limit_date')
    limits = items.groupby('order_id').shipping_limit_date.agg(['min','max','nunique'])
    orders = orders.merge(limits, on='order_id', how='left', validate='one_to_one')
    orders = orders.rename(columns={'min':'handoff_limit','max':'handoff_limit_max','nunique':'item_limit_variants'})
    orders = orders.assign(
        month=orders.purchase.dt.to_period('M').astype(str),
        quarter=orders.purchase.dt.to_period('Q').astype(str),
        transit_days=(orders.delivered.dt.normalize()-orders.purchase.dt.normalize()).dt.days,
        delay_days=(orders.delivered.dt.normalize()-orders.estimate.dt.normalize()).dt.days,
        handoff_days=(orders.carrier.dt.normalize()-orders.handoff_limit.dt.normalize()).dt.days,
        available_days=(orders.estimate.dt.normalize()-orders.handoff_limit.dt.normalize()).dt.days,
        transit_from_carrier=(orders.delivered.dt.normalize()-orders.carrier.dt.normalize()).dt.days,
    )
    # Cause attribution uses a stated counterfactual, not a causal claim: a late order is
    # "Seller handoff only" when the handoff missed the item deadline but the recorded
    # transit still fit the window the deadline left; "Both" when transit also exceeded it;
    # "Transit only" when the handoff met the deadline and the arrival was still late.
    late = orders.delay_days.gt(0)
    handoff_late = orders.handoff_days.gt(0).fillna(False)
    transit_excess = orders.transit_from_carrier.gt(orders.available_days).fillna(False)
    orders = orders.assign(
        delay_cause=np.select(
            [orders.carrier.isna(), ~late, ~handoff_late, transit_excess],
            ['Unknown','On time','Transit only','Both'], default='Seller handoff only'),
        handoff_late=handoff_late, transit_excess=transit_excess,
        limit_after_estimate=orders.available_days.lt(0),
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
                 order_without_carrier_date=int(orders.carrier.isna().sum()),
                 order_with_varying_item_shipping_limits=int(orders.item_limit_variants.gt(1).sum()),
                 order_with_shipping_limit_after_estimate=int(orders.limit_after_estimate.sum()),
                 order_with_carrier_before_purchase=int(orders.carrier.lt(orders.purchase).sum()),
                 order_with_delivery_before_carrier=int(orders.delivered.lt(orders.carrier).sum()),
                 delay_cause_counts=orders.delay_cause.value_counts().to_dict(),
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


# Illustrative cost inputs. None of these are Olist figures; they exist so a reader can
# substitute their own operating numbers. The model reports a cost exposure under stated
# assumptions, never savings, avoided cost or return on investment.
COST_ASSUMPTIONS = {
    'Proactive contact cost per late order (BRL)': {
        'low':'0.75','mid':'1.50','high':'3.00',
        'basis':'Illustrative assumption: one email or SMS per contacted late order.'},
    'Share of late orders contacted (share)': {
        'low':'0.50','mid':'0.75','high':'1.00',
        'basis':'Illustrative assumption: how many late customers get a proactive message.'},
    'Share of late orders needing a resend or partial refund (share)': {
        'low':'0.01','mid':'0.03','high':'0.06',
        'basis':'Illustrative assumption: share of late orders that need a make-good.'},
    'Resend or make-good cost per case (BRL)': {
        'low':'25','mid':'35','high':'45',
        'basis':'Illustrative assumption: replacement freight, refund or voucher.'},
    'Incremental churn among late customers (share)': {
        'low':'0.02','mid':'0.05','high':'0.09',
        'basis':'Illustrative assumption: extra customers lost that would have returned.'},
    'Lost contribution per churned customer (BRL)': {
        'low':'40','mid':'60','high':'80',
        'basis':'Illustrative assumption: future margin lost per churned customer.'},
}


def cost_scenarios(orders, causes):
    """Cost exposure for four populations under low, mid and high assumptions."""
    late = orders.late
    populations = {'All late orders': late}
    populations['Seller-attributable late orders'] = orders.late_cause.isin(['Seller handoff only','Both'])
    populations['Transit-attributable late orders'] = orders.late_cause.isin(['Transit only','Both'])
    if 'SP to RJ' in set(causes.corridor):
        populations['Sao Paulo to Rio de Janeiro late orders'] = (
            late & orders.seller_state.eq('SP') & orders.customer_state.eq('RJ'))
    rows = []
    for label, mask in populations.items():
        n = int(mask.sum())
        for scenario in ('low','mid','high'):
            contact = float(COST_ASSUMPTIONS['Proactive contact cost per late order (BRL)'][scenario])
            share = float(COST_ASSUMPTIONS['Share of late orders contacted (share)'][scenario])
            resend_share = float(COST_ASSUMPTIONS['Share of late orders needing a resend or partial refund (share)'][scenario])
            resend_cost = float(COST_ASSUMPTIONS['Resend or make-good cost per case (BRL)'][scenario])
            churn_share = float(COST_ASSUMPTIONS['Incremental churn among late customers (share)'][scenario])
            margin = float(COST_ASSUMPTIONS['Lost contribution per churned customer (BRL)'][scenario])
            contacted = round(n*share); resends = round(n*resend_share); churned = round(n*churn_share)
            total = contacted*contact + resends*resend_cost + churned*margin
            rows.append(dict(population=label,scenario=scenario,late_orders=n,contacted=contacted,
                             contact_cost=round(contacted*contact,2),resends=resends,
                             resend_cost=round(resends*resend_cost,2),churned=churned,
                             churn_cost=round(churned*margin,2),illustrative_total_cost=round(total,2),
                             cost_per_late_order=round(total/n,2) if n else 0.0))
    return pd.DataFrame(rows)


def analyze(orders, audit, extra, out):
    orders = orders.assign(late=orders.delay_days.gt(0), reviewed=orders.review_score.notna(),
                           late_cause=orders.delay_cause.where(orders.delay_days.gt(0),'On time'))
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

    # Cause decomposition. "Seller" means the carrier handoff missed the item shipping
    # deadline; "transit" means the recorded arrival exceeded the window that remained after
    # a compliant handoff. An order can carry both labels, so the two shares overlap.
    cause_cols = ['On time','Transit only','Seller handoff only','Both','Unknown']
    origin = orders.assign(origin=orders.seller_state.fillna('Unassigned'))
    grouped = origin.groupby(['origin','customer_state'], observed=True)
    causes = (grouped.delay_cause.value_counts().unstack(fill_value=0)
              .reindex(columns=cause_cols, fill_value=0))
    causes['orders'] = grouped.size()
    causes['late_orders'] = grouped.late.sum().astype(int)
    causes['late_rate'] = causes.late_orders/causes.orders
    causes['seller_attributable'] = causes['Seller handoff only']+causes['Both']
    causes['transit_attributable'] = causes['Transit only']+causes['Both']
    causes['seller_late_rate'] = causes.seller_attributable/causes.orders
    causes['transit_late_rate'] = causes.transit_attributable/causes.orders
    causes['seller_share_of_late'] = (causes.seller_attributable/causes.late_orders).where(causes.late_orders.gt(0))
    causes['transit_share_of_late'] = (causes.transit_attributable/causes.late_orders).where(causes.late_orders.gt(0))
    causes['handoff_late_share'] = causes['Seller handoff only'].add(causes['Both']).div(causes.orders)
    causes = causes.rename_axis(['seller_state','customer_state']).reset_index()
    causes['corridor'] = causes.seller_state+' to '+causes.customer_state
    causes = causes.sort_values(['late_orders','orders','corridor'],ascending=[False,False,True]).reset_index(drop=True)
    handoff = (orders.assign(band=pd.cut(orders.handoff_days,[-np.inf,0,2,7,np.inf],
                labels=['Met the deadline','1-2 days late','3-7 days late','8+ days late']))
              .groupby('band',observed=True).agg(orders=('late','size'),late_orders=('late','sum')))
    handoff['late_rate'] = handoff.late_orders/handoff.orders
    handoff = handoff.reset_index()
    costs = cost_scenarios(orders, causes)
    late_known = orders.late & orders.carrier.notna()
    seller_late = int(orders.late_cause.isin(['Seller handoff only','Both']).sum())
    transit_late = int(orders.late_cause.isin(['Transit only','Both']).sum())
    alt_handoff = (orders.carrier.dt.normalize()-orders.handoff_limit_max.dt.normalize()).dt.days.gt(0).fillna(False)
    priority = causes.set_index('corridor').loc['SP to RJ'] if 'SP to RJ' in set(causes.corridor) else None
    extra = {**extra,
             'late_orders_with_known_handoff': int(late_known.sum()),
             'seller_only_late': int(orders.late_cause.eq('Seller handoff only').sum()),
             'transit_only_late': int(orders.late_cause.eq('Transit only').sum()),
             'both_late': int(orders.late_cause.eq('Both').sum()),
             'seller_attributable_late': seller_late,
             'transit_attributable_late': transit_late,
             'seller_share_of_late': seller_late/int(orders.late.sum()),
             'transit_share_of_late': transit_late/int(orders.late.sum()),
             'handoff_late_orders': int(orders.handoff_days.gt(0).fillna(False).sum()),
             'handoff_late_share_of_delivered': float(orders.handoff_days.gt(0).fillna(False).mean()),
             'median_handoff_delay_days': float(orders.loc[orders.handoff_days.gt(0),'handoff_days'].median()),
             'p90_handoff_delay_days': float(orders.loc[orders.handoff_days.gt(0),'handoff_days'].quantile(.9)),
             'median_transit_excess_days_late': float((orders.loc[orders.late,'transit_from_carrier']-orders.loc[orders.late,'available_days']).median()),
             'seller_late_orders_using_latest_item_limit': int((orders.late & alt_handoff).sum()),
             'sp_rj_seller_attributable': int(priority.seller_attributable) if priority is not None else 0,
             'sp_rj_transit_attributable': int(priority.transit_attributable) if priority is not None else 0,
             'sp_rj_seller_share_of_late': float(priority.seller_share_of_late) if priority is not None else 0.0,
             'sp_rj_transit_share_of_late': float(priority.transit_share_of_late) if priority is not None else 0.0}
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
    for key, table in dict(audit=audit,routes=routes,monthly=months,rating_bands=bands,ratings=ratings_table,
                           sensitivity=sensitivity,review_timing=timing,delay_causes=causes,
                           handoff_lateness=handoff,cost_sensitivity=costs,
                           cost_assumptions=pd.DataFrame(COST_ASSUMPTIONS).T.reset_index().rename(columns={'index':'parameter'})).items():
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
        pinned=json.loads(manifest.read_text())
        require(all(hashes[k]==pinned[k] for k in hashes),'Source hashes differ. Inspect the dataset before using --allow-source-changes.')
    orders,audit,extra=make_cohort(tables)
    analyze(orders,audit,{**extra, 'input_sha256':hashes},a.out)

if __name__=='__main__':
    main()
