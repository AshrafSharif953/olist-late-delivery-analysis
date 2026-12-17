"""Render the four portfolio figures from the pipeline's aggregate outputs."""
from pathlib import Path
import argparse
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mt
import numpy as np
import pandas as pd

INK, SECOND, TEAL, MUTE, GRID = '#251f21','#585254','#34796b','#b1b8bd','#eae9ea'
plt.rcParams.update({'font.family':'DejaVu Sans','text.color':INK,'axes.labelcolor':SECOND,
    'xtick.color':SECOND,'ytick.color':SECOND,'font.size':12,'axes.spines.top':False,
    'axes.spines.right':False,'axes.spines.left':False,'axes.spines.bottom':False,'axes.axisbelow':True})


def panel(title, subtitle, footer, h=3.9):
    f, a=plt.subplots(figsize=(10,h))
    f.text(.065,.94,title,fontsize=20,weight='bold',va='top')
    f.text(.065,.84,subtitle,fontsize=11,color=SECOND,va='top')
    f.text(.065,.025,footer,fontsize=9,color=SECOND,va='bottom')
    f.subplots_adjust(left=.12,right=.93,top=.77,bottom=.19)
    a.tick_params(axis='both',length=0)
    return f,a


def save(f,out,stem):
    f.savefig(out/f'{stem}.png',dpi=180,facecolor='white')
    plt.close(f)


def generate(out):
    routes=pd.read_csv(out/'routes.csv').head(8)
    monthly=pd.read_csv(out/'monthly.csv')
    b=pd.read_csv(out/'rating_bands.csv')
    s=pd.read_csv(out/'sensitivity.csv').set_index('specification')
    review=pd.read_csv(out/'ratings.csv').set_index('late')
    d=json.loads((out/'summary.json').read_text())
    f,a=panel('High volume and high risk are different problems',
              'Top eight state corridors by late delivered orders. Labels show count and % late.',
              f'Source: Olist / Kaggle. Single-origin-state orders only (n={d["total_route_orders"]:,}). SP = Sao Paulo; RJ = Rio de Janeiro.',5.05)
    a.barh(routes.corridor,routes.late_orders,color=[TEAL if v=='SP to RJ' else MUTE for v in routes.corridor],height=.65)
    a.invert_yaxis(); a.set_xlim(0,routes.late_orders.max()*1.29); a.xaxis.set_major_locator(mt.MultipleLocator(400)); a.grid(axis='x',color=GRID)
    a.set_xlabel('Late orders',loc='right',labelpad=3)
    for i,row in routes.iterrows():
        a.text(row.late_orders+25,i,f'{row.late_orders:,}   |   {row.late_rate:.1%}',va='center',fontsize=11,
               weight='bold' if row.corridor=='SP to RJ' else 'normal')
    save(f,out,'01_corridor_priorities')
    peak=monthly.late_rate.idxmax(); later=monthly.index[monthly.month.eq('2018-06')][0]
    f,a=panel('The March 2018 purchase cohort was 19.0% late',
              'Late share by purchase month, with 95% Wilson reference intervals and monthly order counts.',
              'Source: Olist / Kaggle. Dashed line = overall late rate. Wilson intervals assume independent orders.',4.5)
    a.set_position([.12,.36,.81,.40]); xmonth=np.arange(len(monthly))
    a.fill_between(xmonth,monthly.wilson_low,monthly.wilson_high,color=TEAL,alpha=.18,linewidth=0)
    a.plot(xmonth,monthly.late_rate,marker='o',markersize=4,color=TEAL,linewidth=2)
    a.axhline(d['total_late']/d['total_delivered'],color=SECOND,linestyle='--',linewidth=1,alpha=.7)
    a.annotate(f'{monthly.loc[peak,"late_rate"]:.1%}',(peak,monthly.loc[peak,'late_rate']),xytext=(1,10),textcoords='offset points',ha='center',weight='bold')
    a.annotate(f'{monthly.loc[later,"late_rate"]:.1%}',(later,monthly.loc[later,'late_rate']),xytext=(0,9),textcoords='offset points',ha='center')
    a.set_xticks([]); a.set_xlim(-.65,19.65)
    a.yaxis.set_major_formatter(mt.PercentFormatter(1,decimals=0)); a.set_ylim(0,.235); a.grid(axis='y',color=GRID)
    counts=f.add_axes([.12,.13,.81,.16]); counts.set_xlim(-.65,19.65)
    colors=[TEAL if idx==peak else MUTE for idx in xmonth]
    counts.bar(xmonth,monthly.orders,color=colors,width=.69); counts.set_ylim(0,8200)
    counts.set_yticks([0,8000],['0','8k']); counts.tick_params(axis='both',length=0,labelsize=10)
    counts.set_ylabel('Orders',fontsize=9,rotation=0,labelpad=22)
    counts.set_xticks([0,3,6,9,12,15,19],['Jan 17','Apr 17','Jul 17','Oct 17','Jan 18','Apr 18','Aug 18'])
    save(f,out,'02_monthly_reliability')
    f,a=panel('Low ratings rise with longer delivery',
              'Share rated 1 or 2 out of 5, by calendar days from purchase to delivery.',
              'Source: Olist / Kaggle. All selected review timings. Dashes indicate no reviewed orders in that group.',4.5)
    f.subplots_adjust(left=.12,right=.93,top=.77,bottom=.29)
    labels=['0-3','4-7','8-14','15-21','22-30','31+']; x=np.arange(len(labels)); w=.32
    for flag,color,name,off in [(False,MUTE,'On time',-w/2),(True,TEAL,'Late',w/2)]:
        fdata=b[b.late.eq(flag)].set_index('band').reindex(labels)
        a.bar(x+off,fdata.rate,w,color=color,label=name)
        for pos,y in zip(x+off,fdata.rate):
            if not pd.isna(y): a.text(pos,y+.014,f'{y:.0%}',ha='center',fontsize=9)
    a.legend(frameon=False,loc='upper left',ncol=2); a.set_xticks(x,labels); a.set_ylim(0,.87)
    for i,flag in enumerate([False,True]):
        ns=b[b.late.eq(flag)].set_index('band').reindex(labels).n
        a.text(-.012,-.20-i*.102,'On time n' if not flag else 'Late n',transform=a.transAxes,ha='right',va='center',fontsize=9,color=SECOND)
        for xp,n in zip(x,ns):
            a.text(xp,-.20-i*.102,f'{int(n):,}' if pd.notna(n) else '–',transform=a.get_xaxis_transform(),ha='center',va='center',fontsize=9,color=SECOND)

    a.yaxis.set_major_formatter(mt.PercentFormatter(1,decimals=0)); a.grid(axis='y',color=GRID)
    save(f,out,'03_rating_by_speed')
    gap=100*(review.loc[True,'rate']-review.loc[False,'rate'])
    vals=[gap,s.loc['Exact days + quarter','gap_pp'],s.loc['All review timings on post-delivery support','gap_pp'],s.loc['Only reviews answered after delivery','gap_pp']]
    f,a=panel('When the answer was recorded changes the story',
              'Late minus on-time share of 1-2 star reviews, in percentage points.',
              'Source: Olist / Kaggle. Fixed-mix rows share 66 duration × quarter cells and post-delivery weights.',4.32)
    f.subplots_adjust(left=.315,right=.94,top=.76,bottom=.19)
    names=['Unadjusted (all reviewed)','Same days + quarter','Fixed mix, all timings','Fixed mix, post-delivery only']
    ns=[int(review.n.sum()),int(s.loc['Exact days + quarter','retained']),int(s.loc['All review timings on post-delivery support','retained']),int(s.loc['Only reviews answered after delivery','retained'])]
    order=[2,3,1,0]
    names, vals, ns = ([series[i] for i in order] for series in [names,vals,ns])
    bars=a.barh(names,vals,color=[TEAL,TEAL,MUTE,MUTE],height=.62)
    a.invert_yaxis(); a.set_xlim(0,62); a.xaxis.set_major_locator(mt.MultipleLocator(10)); a.grid(axis='x',color=GRID)
    for bar,v in zip(bars,vals): a.text(v+.65,bar.get_y()+bar.get_height()/2,f'+{v:.1f} pp',va='center',weight='bold')
    a.set_yticks(list(range(len(names))),[f'{name}\n(n={n:,})' for name,n in zip(names,ns)],fontsize=10)
    save(f,out,'04_review_timing_sensitivity')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--out',type=Path,default=Path('output'))
    generate(p.parse_args().out)
