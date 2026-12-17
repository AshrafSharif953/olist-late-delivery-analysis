"""Build dashboard inputs from the same pinned order cohort as the published report."""
import argparse
import json
from pathlib import Path
import pandas as pd
from src.analyze import make_cohort, read_tables, require

ROOT = Path(__file__).resolve().parents[1]


def build(data, analysis, docs):
    tables, hashes = read_tables(data)
    require(hashes == json.loads((ROOT/'data_manifest.json').read_text()), 'Source fingerprints changed')
    orders, _, _ = make_cohort(tables)
    cube = (orders.assign(late=orders.delay_days.gt(0), seller_state=orders.seller_state.fillna('Unassigned'))
        .groupby(['month','seller_state','customer_state'], observed=True)
        .late.agg(orders='size',late_orders='sum').reset_index())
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
    docs.mkdir(parents=True,exist_ok=True)
    cube.to_csv(docs/'monthly_routes.csv',index=False)
    payload = {'columns':list(cube.columns),'rows':cube.values.tolist(),'review':review}
    (docs/'data.json').write_text(json.dumps(payload,separators=(',',':'))+'\n',encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data',type=Path,default=Path('raw'))
    p.add_argument('--analysis',type=Path,default=Path('output'))
    p.add_argument('--docs',type=Path,default=Path('docs'))
    a=p.parse_args(); build(a.data,a.analysis,a.docs)
