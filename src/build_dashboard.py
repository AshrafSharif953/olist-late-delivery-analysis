"""Build dashboard inputs from the same pinned order cohort as the published report."""
import argparse
import json
from pathlib import Path
import pandas as pd
from src.analyze import make_cohort, read_tables, require

ROOT = Path(__file__).resolve().parents[1]


def build(data, analysis, docs):
    tables, hashes = read_tables(data)
    manifest=json.loads((ROOT/'data_manifest.json').read_text())
    require(all(hashes[k]==manifest[k] for k in hashes), 'Source fingerprints changed')
    orders, _, _ = make_cohort(tables)
    base = orders.assign(late=orders.delay_days.gt(0), seller_state=orders.seller_state.fillna('Unassigned'))
    grouped = base.groupby(['month','seller_state','customer_state'], observed=True)
    cube = grouped.late.agg(orders='size',late_orders='sum').reset_index()
    for column,label in [('transit_only','Transit only'),('seller_only','Seller handoff only'),
                         ('both','Both'),('cause_unknown','Unknown')]:
        cube[column] = grouped.delay_cause.apply(lambda values, target=label: int(values.eq(target).sum())).to_numpy()
    meta = json.loads((analysis/'summary.json').read_text())
    assigned = cube[cube.seller_state.ne('Unassigned')]
    require((int(cube.orders.sum()),int(cube.late_orders.sum())) == (meta['total_delivered'],meta['total_late']), 'Dashboard total differs from report')
    require((int(assigned.orders.sum()),int(assigned.late_orders.sum())) == (meta['total_route_orders'],meta['total_route_late']), 'Assigned-route total differs from report')
    published_months = pd.read_csv(analysis/'monthly.csv').set_index('month')
    require(cube.groupby('month')[['orders','late_orders']].sum().equals(published_months[['orders','late_orders']]), 'Monthly totals differ from report')
    s = pd.read_csv(analysis/'sensitivity.csv').set_index('specification')
    spec = ['All review timings on post-delivery support','Only reviews answered after delivery']
    review = [{'label': label, 'gap': round(float(s.loc[key,'gap_pp']),4),
               'n': int(s.loc[key,'retained']), 'cells': int(s.loc[key,'cells'])}
              for key,label in zip(spec,['All answer timings','At or after delivery'])]
    costs = pd.read_csv(analysis/'cost_sensitivity.csv')
    cost = [{ 'population':r.population,'scenario':r.scenario,'late_orders':int(r.late_orders),
              'total':round(float(r.illustrative_total_cost),2),'per_late_order':round(float(r.cost_per_late_order),2)}
            for r in costs.itertuples()]
    handoff = pd.read_csv(analysis/'handoff_lateness.csv')
    handoff_rows = [{'band':r.band,'orders':int(r.orders),'late':int(r.late_orders),
                     'rate':round(float(r.late_rate),4)} for r in handoff.itertuples()]
    assumptions = pd.read_csv(analysis/'cost_assumptions.csv')
    drivers=None
    if (analysis/'transit_summary.json').exists():
        transit=json.loads((analysis/'transit_summary.json').read_text())
        bands=pd.read_csv(analysis/'transit_bands.csv')
        drivers={'summary':{k:transit[k] for k in ('orders_with_distance','median_distance_km','late_share_promise_too_tight',
                    'late_share_slow_transit','share_promise_below_typical','median_days_past_promise','p90_days_past_promise',
                    'share_late_within_3_days','black_friday')},
            'bands':[{'band':r.band,'orders':int(r.orders),'late_rate':round(float(r.late_rate),4),
                      'median_promised':float(r.median_promised_days),'median_actual':float(r.median_actual_days),
                      'median_gap':float(r.median_actual_minus_promise)} for r in bands.itertuples()],
            'groups':[{'driver':'Promised window','group':r.group,'orders':int(r.orders),'late_rate':round(float(r.late_rate),4)}
                      for name,label in [('promise_effect','Promised window'),('weight_effect','Parcel weight'),('seller_size_effect','Seller order volume')]
                      for r in pd.read_csv(analysis/f'{name}.csv').itertuples()]}
    docs.mkdir(parents=True,exist_ok=True)
    cube.to_csv(docs/'monthly_routes.csv',index=False)
    payload = {'columns':list(cube.columns),'rows':cube.values.tolist(),'review':review,
               'cost':cost,'handoff':handoff_rows,
               'cost_assumptions':assumptions.to_dict(orient='records'),'drivers':drivers,
               'causes':{'seller_only':int(cube.seller_only.sum()),'transit_only':int(cube.transit_only.sum()),
                         'both':int(cube.both.sum()),'unknown':int(cube.cause_unknown.sum()),
                         'seller_attributable':int(meta['seller_attributable_late']),
                         'transit_attributable':int(meta['transit_attributable_late']),
                         'seller_share_of_late':round(float(meta['seller_share_of_late']),4),
                         'transit_share_of_late':round(float(meta['transit_share_of_late']),4),
                         'handoff_late_orders':int(meta['handoff_late_orders']),
                         'handoff_late_share':round(float(meta['handoff_late_share_of_delivered']),4)}}
    (docs/'data.json').write_text(json.dumps(payload,separators=(',',':'))+'\n',encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data',type=Path,default=Path('raw'))
    p.add_argument('--analysis',type=Path,default=Path('output'))
    p.add_argument('--docs',type=Path,default=Path('docs'))
    a=p.parse_args(); build(a.data,a.analysis,a.docs)
