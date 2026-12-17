"""Generate the fixed-scope case study PDF from the audited outputs."""
import argparse
from pathlib import Path
import json
import pandas as pd
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

INK, MUTED, TEAL, SAND, RULE = map(HexColor, ('#251f21','#585254','#34796b','#f4efec','#eae9ea'))
W,H=A4
M=43
BODY=W-2*M
CASE='Late deliveries, before and after arrival'
DATA='https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce'
LICENSE='https://creativecommons.org/licenses/by-nc-sa/4.0/'


def report(out, target):
    c=Canvas(str(target),pagesize=A4)
    c.setTitle(f'{CASE} | Olist case study')
    d=json.loads((out/'summary.json').read_text())
    a=pd.read_csv(out/'audit.csv')
    r=pd.read_csv(out/'routes.csv').set_index('corridor')
    ratings=pd.read_csv(out/'ratings.csv').set_index('late')
    s=pd.read_csv(out/'sensitivity.csv').set_index('specification')
    month=pd.read_csv(out/'monthly.csv').set_index('month')

    def line(text, x, top, size=10, bold=False, color=INK):
        c.setFillColor(color); c.setFont('Helvetica-Bold' if bold else 'Helvetica',size)
        c.drawString(x,H-top-size,text)

    def para(text, x, top, width=BODY, size=11, leading=16, color=INK):
        p=Paragraph(text,ParagraphStyle('body',fontName='Helvetica',fontSize=size,leading=leading,textColor=color,alignment=TA_LEFT))
        _,height=p.wrap(width,H); p.drawOn(c,x,H-top-height); return top+height

    def hr(top):
        c.setStrokeColor(RULE); c.line(M,H-top,W-M,H-top)

    def start(section,no):
        c.setFillColor(TEAL); c.rect(M,H-43,24,3,fill=1,stroke=0)
        line('OLIST  /  BRAZILIAN E-COMMERCE  /  PORTFOLIO CASE STUDY',M+34,33,9,True,TEAL)
        hr(56)
        hr(H-42)
        line(section,M,H-32,8,False,MUTED)
        c.setFillColor(MUTED); c.setFont('Helvetica',8); c.drawRightString(W-M,22,f'{no:02d} / 06')

    def heading(title, sub):
        line(title,M,76,26,True)
        return para(sub,M,118,size=11,leading=16,color=MUTED)

    def block(title, text, top):
        line(title,M,top,12,True)
        return para(text,M,top+22,size=11,leading=16)+18

    def image(name, top):
        im=ImageReader(str(out/f'{name}.png')); iw,ih=im.getSize(); ih=BODY*ih/iw
        c.drawImage(im,M,H-top-ih,width=BODY,height=ih)
        return top+ih

    start('Executive brief',1)
    line('Late deliveries, before',M,78,36,True)
    line('and after arrival',M,119,36,True)
    para('A delivery reliability and review-timing audit of real Olist orders in Brazil, purchased January 2017 to August 2018.',M,174,size=14,leading=20,color=MUTED)
    for i,(value,label) in enumerate([(f'{d["total_delivered"]:,}','eligible delivered orders'),(f'{d["total_late"]/d["total_delivered"]:.1%}','late by calendar date'),(f'{d["total_late"]:,}','late delivered orders')]):
        x=M+i*BODY/3
        c.setFillColor(SAND); c.roundRect(x,H-294,BODY/3-9,63,8,fill=1,stroke=0)
        line(value,x+10,237,23,True,TEAL); line(label,x+10,272,9,False,MUTED)
    para('<b>Decision question:</b> Where should a marketplace operations team start auditing late deliveries, and how much does review timing change the relationship between late delivery and poor reviews?',M,319,size=12,leading=17)
    fixed=s.loc['All review timings on post-delivery support']; post=s.loc['Only reviews answered after delivery']
    top=block(f'The headline changes with review timing: +{fixed.gap_pp:.1f} to +{post.gap_pp:.1f} points',
        'On the same delivery-speed and purchase-quarter mix, the late-versus-on-time low-rating gap was much smaller when only answers at or after recorded delivery were counted. The gap depends on which reviews are included.',392)
    top=block('Audit Sao Paulo to Rio de Janeiro first',
        f'That corridor accounted for {int(r.loc["SP to RJ","late_orders"]):,} late orders at a {r.loc["SP to RJ","late_rate"]:.1%} late rate. The within-Sao-Paulo corridor had more late orders ({int(r.loc["SP to SP","late_orders"]):,}), but a lower {r.loc["SP to SP","late_rate"]:.1%} late rate. High volume alone is not evidence of unusually high risk.',top)
    top=block('Separate the feedback streams',
        'Keep pre-delivery feedback as a service-recovery signal and compare post-delivery ratings separately. Before acting on a corridor, check item-level handoff, carrier scans and estimate revisions against a recent comparable cohort.',top)
    para('Independent portfolio analysis. Olist is the data publisher, not a client or employer. Historical, descriptive results only.',M,748,size=9,leading=13,color=MUTED)
    c.showPage()

    start('Operations diagnostics',2)
    heading('Where did late orders cluster?', 'Two views for two decisions: which routes have a lot of late orders, and when did the late rate rise?')
    y=image('01_corridor_priorities',156)
    para(f'The five largest corridors account for <b>{d["top_5_route_share_of_late"]:.1%}</b> of assigned late orders and <b>{d["top_5_route_share_of_volume"]:.1%}</b> of assigned deliveries. Their combined count is largely a volume story; the Sao Paulo to Rio de Janeiro route stands out on both count and rate.',M+4,y+2,width=BODY-8,size=10,leading=14)
    hr(y+53)
    y=image('02_monthly_reliability',y+58)
    para(f'March 2018 recorded <b>{int(month.loc["2018-03","late_orders"]):,}</b> late orders out of {int(month.loc["2018-03","orders"]):,} delivered ({month.loc["2018-03","late_rate"]:.1%}). June was {month.loc["2018-06","late_rate"]:.1%}. The March Wilson reference interval is {month.loc["2018-03","wilson_low"]:.1%} to {month.loc["2018-03","wilson_high"]:.1%}; shared events or sellers can make its independence assumption too optimistic. The chart does not identify what caused the swing.',M+4,y+4,width=BODY-8,size=10,leading=14)
    c.showPage()

    start('Route audit priorities',3)
    heading('Which route should be audited first?', 'Rank comparable-volume routes by the observed count above an aggregate historical benchmark, then confirm the priority with recent data.')
    assigned_rate=d['total_route_late']/d['total_route_orders']
    yy=block('Start with Sao Paulo to Rio de Janeiro',
        f'It carried {r.loc["SP to RJ","share_of_assigned_orders"]:.1%} of assigned deliveries but {r.loc["SP to RJ","share_of_assigned_late"]:.1%} of assigned late orders. Its late rate was {r.loc["SP to RJ","late_rate_vs_assigned_pp"]:+.1f} percentage points versus the {assigned_rate:.1%} assigned baseline.',167)
    choices=r[r.orders.ge(1000)].nlargest(3,'late_above_assigned_benchmark')
    choice_names={'SP to RJ':'Sao Paulo to Rio de Janeiro','SP to BA':'Sao Paulo to Bahia','SP to ES':'Sao Paulo to Espirito Santo','SP to SP':'Sao Paulo to Sao Paulo'}
    xs=[M,M+158,M+219,M+277,M+349,M+427]
    for x,label in zip(xs,['Route','Orders','Late','Late rate','Late share','Vs baseline']): line(label,x,yy,9,True)
    yy+=22
    for route in [*choices.index,'SP to SP']:
        row=r.loc[route]
        for x,val in zip(xs,[choice_names.get(route,route),f'{int(row.orders):,}',f'{int(row.late_orders):,}',f'{row.late_rate:.1%}',f'{row.share_of_assigned_late:.1%}',f'{row.late_rate_vs_assigned_pp:+.1f} pp']):
            line(val,x,yy,9,bold=route=='SP to RJ')
        hr(yy+18); yy+=26
    yy=block('Burden vs. unusual performance',
        f'The top three rows are the ranking among routes with at least 1,000 assigned deliveries, a screening rule for this case. Within-Sao-Paulo is a volume comparator, not the fourth priority. The simple baseline arithmetic gives roughly {r.loc["SP to RJ","late_above_assigned_benchmark"]:,.0f} late orders above benchmark for the top route. It is a triage statistic, not a forecast or a count of avoidable orders.',yy+14)
    yy=block('What to check first',
        'Start with a recent cohort on that route. Break delays into seller handling and carrier transit using handoff and scan data, and compare the estimate shown at checkout with any updates. If the current route does not stand out on both late count and rate, revise the audit queue.',yy)
    block('Denominator', f'Route metrics use {d["total_route_orders"]:,} assigned deliveries and {d["total_route_late"]:,} assigned late orders only. Product mix, seller mix and distance may differ across routes; the aggregate benchmark does not control for them.',yy)
    c.showPage()

    start('Customer feedback',4)
    heading('When did customers answer?', 'A low rating is 1 or 2 stars. Lateness is receipt after the estimated calendar date.')
    y=image('03_rating_by_speed',154)
    para(f'Before adjustment, <b>{ratings.loc[True,"rate"]:.1%}</b> of late rated orders had low ratings versus <b>{ratings.loc[False,"rate"]:.1%}</b> of on-time rated orders. Delivery took a median of {int(d["median_transit_late"])} calendar days for late orders versus {int(d["median_transit_on_time"])} for on-time orders, among all eligible delivered orders.',M+4,y+4,width=BODY-8,size=10,leading=14)
    hr(y+50)
    y=image('04_review_timing_sensitivity',y+55)
    para(f'Olist says survey requests can be sent at receipt or when the estimate is due. <b>{d["reviews_before_delivery_late"]:,} of {int(ratings.loc[True,"n"]):,}</b> late-order answers came before recorded delivery, versus <b>{d["reviews_before_delivery_on_time"]:,} of {int(ratings.loc[False,"n"]):,}</b> on time. Restricting to later answers changes who is observed; +{post.gap_pp:.1f} pp describes that subset and is not an estimate of the effect of lateness.',M+4,y+4,width=BODY-8,size=10,leading=14)
    para(f'<b>Fixed mix, {int(fixed.cells)} cells:</b> All timings: {fixed.late_rate:.1%} late vs {fixed.on_time_rate:.1%} on time (n={int(fixed.retained):,}). At or after delivery: {post.late_rate:.1%} vs {post.on_time_rate:.1%} (n={int(post.retained):,}). These are standardized low-rating rates.',M+4,y+58,width=BODY-8,size=10,leading=14)
    c.showPage()

    start('Methods, limits and source',5)
    heading('How the numbers were built', 'One order is one observation. Five source tables; no raw review text used.')
    yy=159
    line('Cohort flow',M,yy,12,True); yy+=24
    for row in a.itertuples():
        line(row.stage,M+4,yy,9,False)
        c.setFillColor(INK); c.setFont('Helvetica-Bold',9); c.drawRightString(W-M-4,H-yy-9,f'{row.kept:,} kept' + (f'  /  {row.removed:,} removed' if row.removed else ''))
        hr(yy+17); yy+=23
    yy+=8
    yy=block('Joins and unit checks',
        f'Validate primary keys, foreign keys and Brazilian state codes. Resolve item-to-seller state before joining to orders. Exclude {d["order_with_multiple_origin_states"]:,} orders with multiple origin states only from the corridor table. Choose the latest answer per order; {d["chosen_review_dropped_rows"]:,} extra review rows were dropped across the source. Check order, route and review counts independently in SQLite.',yy)
    yy=block('Comparison and sensitivity',
        'For each exact transit-day and purchase-quarter cell, require at least 10 reviews per group. Calculate each group\'s low-rating rate, then use the same pooled cell weights for both groups. The fixed-mix comparison holds the same 66 cell definitions and post-delivery weights across both review samples. See the sensitivity CSV for denominators and alternative definitions.',yy)
    yy=block('What this cannot tell you',
        'The estimated date is a proxy, not proof of the promise customers saw. Answer and delivery timestamps can be imperfect. The post-delivery subset is selected and is not representative of all orders; undelivered orders are outside this metric. State-level corridors do not identify warehouses or carriers, and the 2017-2018 sample cannot describe current performance.',yy)
    yy=block('Data and reuse',f'Data: <link href="{DATA}" color="#34796b">Olist Brazilian E-Commerce Public Dataset</link> (Kaggle), <link href="{LICENSE}" color="#34796b">CC BY-NC-SA 4.0</link>. Raw files are not included. This noncommercial case study changes the source through filtering, joins and aggregation. Reproduce it with the scripts, pinned inputs and dependency list in the project ZIP.',yy)
    assert yy<H-48, yy
    c.showPage()

    start('Diagnostic appendix',6)
    heading('Could the due date explain the shift?', 'Follow-up check: split answers before recorded delivery by whether the estimated calendar date had ended.')
    rows=pd.read_csv(out/'review_timing.csv')
    yy=block('Most pre-delivery late-order answers came after the due date',
        'We looked for a like-for-like comparison of poor ratings before and after the estimated day ended. The split is descriptive evidence about response timing, not about the true survey-send time.',160)
    line('Pre-delivery answers only',M,yy,10,True)
    line('Reviewed',M+331,yy,10,True)
    line('Rated 1-2 stars',M+422,yy,10,True)
    yy+=22
    for lab,late,after in [('Late, by end of estimated day',True,False),('Late, after estimated day',True,True),('On time, by end of estimated day',False,False),('On time, after estimated day',False,True)]:
        cell=rows[rows.late.eq(late)&rows.before_delivery&rows.after_due_day.eq(after)]
        line(lab,M,yy,10); line(f'{int(cell.n.iloc[0]):,}' if len(cell) else '0',M+331,yy,10)
        line(f'{cell.rate.iloc[0]:.1%}' if len(cell) else 'Not defined',M+422,yy,10)
        hr(yy+17); yy+=25
    yy=block('No like-for-like test for this split',
        'An on-time order cannot be awaiting recorded delivery after the due date ends. Even within late orders alone, no exact transit-day and purchase-quarter cell had five or more answers on both sides. The raw comparison is worth showing, but we do not turn it into an adjusted estimate.',yy+16)
    yy=block('Next operational measurement',
        'Log the exact customer-facing estimate at checkout, any changes, the actual handoff and receipt times, and the survey invitation and answer times. A cohort with a consistent survey invitation policy would let the team test whether the rating gap persists without changing the feedback collection window.',yy)
    para('Audit notes: coverage, route denominators, hash manifest, review timing, monthly counts, and all sensitivity results are included in the project files.',M,yy+9,size=10,leading=15,color=MUTED)
    c.showPage(); c.save()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--out',type=Path,default=Path('output')); p.add_argument('--pdf',type=Path,default=Path('Olist_Case_Study.pdf')); args=p.parse_args(); report(args.out,args.pdf)
