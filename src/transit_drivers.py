"""Explain lateness with distance, product, seller scale, promise length and season.

The source has no carrier name. It does have zip prefixes for both sides, product
weight and volume, seller volume, the promised and actual delivery windows, and
purchase dates. This module asks whether late orders are a slow-transit problem or
a promise problem, holding distance bands fixed where that matters.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
from src.analyze import make_cohort, read_tables, require

ROOT=Path(__file__).resolve().parents[1]
EARTH_KM=6371.0088
BANDS=[(0,100),(100,300),(300,600),(600,1000),(1000,1500),(1500,10000)]
BAND_LABELS=['0-100 km','100-300 km','300-600 km','600-1000 km','1000-1500 km','1500+ km']
BLACK_FRIDAY=('2017-11-20','2017-12-03')


def haversine(lat1,lon1,lat2,lon2):
    lat1,lon1,lat2,lon2=map(np.radians,[lat1,lon1,lat2,lon2])
    a=np.sin((lat2-lat1)/2)**2+np.cos(lat1)*np.cos(lat2)*np.sin((lon2-lon1)/2)**2
    return 2*EARTH_KM*np.arcsin(np.sqrt(a))


def load_geo(data):
    geo=pd.read_csv(data/'olist_geolocation_dataset.csv',
                    usecols=['geolocation_zip_code_prefix','geolocation_lat','geolocation_lng'])
    geo=geo.groupby('geolocation_zip_code_prefix')[['geolocation_lat','geolocation_lng']].mean()
    geo=geo.rename(columns={'geolocation_lat':'lat','geolocation_lng':'lng'})
    geo.index=geo.index.astype(int).astype(str).str.zfill(5)
    return geo


def load_products(data):
    prod=pd.read_csv(data/'olist_products_dataset.csv',
                     usecols=['product_id','product_weight_g','product_length_cm','product_height_cm','product_width_cm'])
    prod['volume_cm3']=prod.product_length_cm*prod.product_height_cm*prod.product_width_cm
    return prod


def enrich(orders,data):
    geo=load_geo(data);prod=load_products(data)
    customers=pd.read_csv(data/'olist_customers_dataset.csv',usecols=['customer_id','customer_zip_code_prefix'])
    sellers=pd.read_csv(data/'olist_sellers_dataset.csv',usecols=['seller_id','seller_zip_code_prefix'])
    items=pd.read_csv(data/'olist_order_items_dataset.csv',usecols=['order_id','order_item_id','seller_id','product_id'])
    items=items.merge(prod,on='product_id',how='left',validate='many_to_one')
    per_order=items.groupby('order_id').agg(weight_g=('product_weight_g','sum'),volume_cm3=('volume_cm3','sum'),
                                            items=('order_item_id','size'),sellers=('seller_id','nunique'),
                                            seller_id=('seller_id','first'))
    per_order['seller_orders']=per_order.seller_id.map(per_order.groupby('seller_id').size())
    sellers=sellers.set_index('seller_id')
    seller_zip=sellers.seller_zip_code_prefix.astype(int).astype(str).str.zfill(5)
    per_order['seller_lat']=per_order.seller_id.map(seller_zip).map(geo.lat)
    per_order['seller_lng']=per_order.seller_id.map(seller_zip).map(geo.lng)
    frame=orders.merge(customers,on='customer_id',how='left',validate='many_to_one')
    cust_zip=frame.customer_zip_code_prefix.astype(int).astype(str).str.zfill(5)
    frame['cust_lat']=cust_zip.map(geo.lat)
    frame['cust_lng']=cust_zip.map(geo.lng)
    frame=frame.join(per_order,on='order_id')
    single=frame.sellers.eq(1)
    frame['distance_km']=np.where(single,haversine(frame.cust_lat,frame.cust_lng,frame.seller_lat,frame.seller_lng),np.nan)
    frame['band']=pd.cut(frame.distance_km,[b[0] for b in BANDS]+[BANDS[-1][1]],labels=BAND_LABELS,include_lowest=True,right=False)
    return frame


def band_summary(frame):
    rows=[]
    for label in BAND_LABELS:
        g=frame[frame.band.eq(label)]
        rows.append(dict(band=label,orders=len(g),late=int(g.late.sum()),late_rate=float(g.late.mean()),
                         median_promised_days=float(g.promised_days.median()),median_actual_days=float(g.actual_days.median()),
                         median_actual_minus_promise=float((g.actual_days-g.promised_days).median()),
                         share_promise_below_typical=float(g.promise_below_typical.mean()) if 'promise_below_typical' in g else np.nan))
    return pd.DataFrame(rows)


def classify(frame):
    """Compare each order with the typical actual transit for its distance band."""
    typical=frame.groupby('band',observed=True).actual_days.median().rename('typical_days')
    frame=frame.join(typical,on='band')
    frame['promise_below_typical']=frame.promised_days.lt(frame.typical_days)
    frame['slower_than_typical']=frame.actual_days.gt(frame.typical_days)
    late=frame.late
    frame['cause']=np.select(
        [~late,late&frame.promise_below_typical&~frame.slower_than_typical,
         late&~frame.promise_below_typical&frame.slower_than_typical,
         late&frame.promise_below_typical&frame.slower_than_typical],
        ['On time','Promise too tight','Slow transit','Both'],default='Neither')
    return frame


def standardized(frame,key,bins=None,labels=None):
    """Late rate by group, reweighted to the overall distance-band mix."""
    if bins is not None:
        frame=frame.assign(group=pd.cut(frame[key],bins,labels=labels,include_lowest=True))
    else:
        frame=frame.assign(group=frame[key])
    cells=frame.dropna(subset=['group']).groupby(['group','band'],observed=True).late.agg(['size','mean']).reset_index()
    weights=frame.dropna(subset=['band']).groupby('band',observed=True).size()
    weights=weights/weights.sum()
    cells=cells.join(weights.rename('weight'),on='band')
    cells=cells[cells['size']>=50]
    out=cells.groupby('group',observed=True).apply(
        lambda d:pd.Series({'orders':int(d['size'].sum()),
                            'late_rate':float((d['mean']*d.weight).sum()/d.weight.sum())}),include_groups=False)
    return out.reset_index()


def seasonality(frame):
    monthly=[]
    weights=frame.dropna(subset=['band']).groupby('band',observed=True).size()
    weights=weights/weights.sum()
    for month,g in frame.dropna(subset=['band']).groupby('month',observed=True):
        cells=g.groupby('band',observed=True).late.agg(['size','mean'])
        cells=cells.join(weights.rename('w'),how='inner');cells=cells[cells['size']>=100]
        if cells.empty:continue
        monthly.append(dict(month=month,orders=int(g.shape[0]),
                            late_rate=float(g.late.mean()),
                            standardized_late_rate=float((cells['mean']*cells.w).sum()/cells.w.sum())))
    monthly=pd.DataFrame(monthly)
    bf=frame[frame.purchase.between(*BLACK_FRIDAY)&frame.distance_km.notna()]
    base=frame[(~frame.purchase.between(*BLACK_FRIDAY))&frame.distance_km.notna()]
    def rate(d):return float(d.late.mean())
    peak=dict(orders=int(len(bf)),late_rate=rate(bf),baseline_late_rate=rate(base),
              median_promised=float(bf.promised_days.median()),baseline_promised=float(base.promised_days.median()),
              median_actual=float(bf.actual_days.median()),baseline_actual=float(base.actual_days.median()))
    return monthly,peak


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data',type=Path,default=Path('raw'))
    p.add_argument('--out',type=Path,default=Path('output'))
    a=p.parse_args()
    tables,hashes=read_tables(a.data)
    manifest=json.loads((ROOT/'data_manifest.json').read_text())
    for name in ('geolocation','products'):
        digest=hashlib.sha256((a.data/f'olist_{name}_dataset.csv').read_bytes()).hexdigest()
        require(digest==manifest[name],f'Unrecognized {name} snapshot')
    orders,_,_=make_cohort(tables)
    frame=orders.assign(late=orders.delay_days.gt(0),
                        promised_days=(orders.estimate.dt.normalize()-orders.purchase.dt.normalize()).dt.days,
                        actual_days=(orders.delivered.dt.normalize()-orders.purchase.dt.normalize()).dt.days)
    frame=enrich(frame,a.data)
    frame=classify(frame)
    known=frame[frame.distance_km.notna()]
    require(len(known)>80000,'Too few orders with a distance')
    bands=band_summary(frame)
    causes=frame[frame.late].cause.value_counts().rename_axis('cause').reset_index(name='orders')
    causes['share_of_late']=causes.orders/causes.orders.sum()
    causes_by_band=(frame[frame.late].groupby(['band','cause'],observed=True).size().unstack(fill_value=0))
    causes_by_band=causes_by_band.div(causes_by_band.sum(axis=1),axis=0).reset_index()
    promise=standardized(frame,'promised_days',[-1,3,7,10,14,21,30,1000],['0-3','4-7','8-10','11-14','15-21','22-30','31+'])
    weight=standardized(frame,'weight_g',[-1,500,1000,2000,5000,10000,100000],['<=0.5 kg','0.5-1 kg','1-2 kg','2-5 kg','5-10 kg','10+ kg'])
    seller=standardized(frame,'seller_orders',[0,20,100,500,2000,100000],['1-20','21-100','101-500','501-2000','2000+'])
    monthly,peak=seasonality(frame)
    # How far past the promise late orders land, and where the promise sits in the
    # distribution of actual transit for the same distance band.
    depth=frame[frame.late].actual_days-frame[frame.late].promised_days
    depth_table=pd.DataFrame([{'measure':'Late orders','value':int(len(depth))},
        {'measure':'Median days past promise','value':float(depth.median())},
        {'measure':'75th percentile days past promise','value':float(depth.quantile(.75))},
        {'measure':'90th percentile days past promise','value':float(depth.quantile(.90))},
        {'measure':'Share at most 3 days past','value':float(depth.le(3).mean())},
        {'measure':'Share at most 7 days past','value':float(depth.le(7).mean())}])
    promise_pct=known.groupby('band',observed=True).apply(
        lambda d:pd.Series({'orders':int(len(d)),'late_rate':float(d.late.mean()),
                            'promise_percentile':float((d.actual_days<=d.promised_days).mean()),
                            'median_promised':float(d.promised_days.median()),
                            'p90_actual':float(d.actual_days.quantile(.9))}),include_groups=False).reset_index()
    routes=known[known.seller_state.notna()].groupby(['seller_state','customer_state']).apply(
        lambda d:pd.Series({'orders':int(len(d)),'late_rate':float(d.late.mean()),
                            'promise_percentile':float((d.actual_days<=d.promised_days).mean()),
                            'median_distance_km':float(d.distance_km.median()),
                            'median_promised':float(d.promised_days.median()),
                            'median_actual':float(d.actual_days.median()),
                            'p90_actual':float(d.actual_days.quantile(.9))}),include_groups=False).reset_index()
    routes=routes[routes.orders>=250].sort_values('late_rate',ascending=False)
    # The promise percentile is one minus the late rate by definition, so no correlation is reported.
    a.out.mkdir(parents=True,exist_ok=True)
    for name,table in dict(transit_bands=bands,transit_causes=causes,transit_causes_by_band=causes_by_band,
                           promise_effect=promise,weight_effect=weight,seller_size_effect=seller,
                           seasonality=monthly,transit_depth=depth_table,promise_percentile=promise_pct,
                           route_promise=routes).items():
        table.to_csv(a.out/f'{name}.csv',index=False)
    summary=dict(orders_with_distance=int(len(known)),share_with_distance=float(len(known)/len(frame)),
                 median_distance_km=float(known.distance_km.median()),
                 late_share_promise_too_tight=float(causes.set_index('cause').share_of_late.get('Promise too tight',0)),
                 late_share_slow_transit=float(causes.set_index('cause').share_of_late.get('Slow transit',0)),
                 late_share_both=float(causes.set_index('cause').share_of_late.get('Both',0)),
                 late_orders_classified=int(causes.orders.sum()),
                 orders_with_promise_below_typical=int(frame.promise_below_typical.sum()),
                 share_promise_below_typical=float(frame.promise_below_typical.mean()),
                 black_friday=peak,
                 late_rate_shortest_promise=float(promise.late_rate.iloc[0]),
                 late_rate_longest_promise=float(promise.late_rate.iloc[-1]),
                 late_rate_smallest_seller=float(seller.late_rate.iloc[0]),
                 late_rate_largest_seller=float(seller.late_rate.iloc[-1]),
                 late_rate_lightest=float(weight.late_rate.iloc[0]),
                 late_rate_heaviest=float(weight.late_rate.iloc[-1]),
                 median_days_past_promise=float(depth.median()),
                 p90_days_past_promise=float(depth.quantile(.9)),
                 share_late_within_3_days=float(depth.le(3).mean()),
                 promise_percentile_by_band={r.band:round(float(r.promise_percentile),4) for r in promise_pct.itertuples()},
                 routes_with_distance=int(len(routes)))
    (a.out/'transit_summary.json').write_text(json.dumps(summary,indent=2,default=float)+'\n')
    print(json.dumps(summary,indent=2,default=float))
    print(bands.to_string(index=False))
    print(causes.to_string(index=False))
    print(promise.to_string(index=False))
    print(seller.to_string(index=False))
    print(weight.to_string(index=False))
    print(monthly.tail(6).to_string(index=False))

if __name__=='__main__': main()
