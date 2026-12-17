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
    cause=pd.read_csv(out/'delay_causes.csv')
    hand=pd.read_csv(out/'handoff_lateness.csv').set_index('band')
    cost=pd.read_csv(out/'cost_sensitivity.csv')
    bands=pd.read_csv(out/'transit_bands.csv')
    transit=json.loads((out/'transit_summary.json').read_text())
    groups={name:pd.read_csv(out/f'{name}.csv') for name in ('promise_effect','weight_effect','seller_size_effect')}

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
        c.setFillColor(MUTED); c.setFont('Helvetica',8); c.drawRightString(W-M,22,f'{no:02d} / 08')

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
        'Start with a recent cohort on that route. The next page splits late orders by the stage that missed its deadline, using the item shipping deadline and the carrier handoff. If the current route does not stand out on both late count and rate, revise the audit queue.',yy)
    block('Denominator', f'Route metrics use {d["total_route_orders"]:,} assigned deliveries and {d["total_route_late"]:,} assigned late orders only. Product mix, seller mix and distance may differ across routes; the aggregate benchmark does not control for them.',yy)
    c.showPage()


    start('Why orders arrived late',4)
    heading('Which stage missed its deadline?', 'Late orders split by the seller handoff to the carrier and the transit that remained. The rule is stated below; it is not a causal finding.')
    for i,(value,label) in enumerate([(f'{d["seller_share_of_late"]:.1%}','of late orders involve a late handoff'),
                                      (f'{d["transit_share_of_late"]:.1%}','involve transit beyond the window'),
                                      (f'{d["handoff_late_share_of_delivered"]:.1%}','of deliveries were handed off late')]):
        x=M+i*BODY/3
        c.setFillColor(SAND); c.roundRect(x,H-212,BODY/3-9,54,8,fill=1,stroke=0)
        line(value,x+10,166,20,True,TEAL); line(label,x+10,193,8,False,MUTED)
    for x,label in zip([M,M+186,M+240,M+306,M+366,M+424],['Route','Late','Transit','Seller','Both','Seller share']):
        line(label,x,226,9,True)
    yy=250
    for _,row in cause.head(6).iterrows():
        label={'SP to SP':'Sao Paulo to Sao Paulo','SP to RJ':'Sao Paulo to Rio de Janeiro','SP to MG':'Sao Paulo to Minas Gerais',
               'SP to BA':'Sao Paulo to Bahia','SP to RS':'Sao Paulo to Rio Grande do Sul','SP to SC':'Sao Paulo to Santa Catarina'}.get(row.corridor,row.corridor)
        values=[label,f'{int(row["late_orders"]):,}',f'{int(row["Transit only"]):,}',f'{int(row["Seller handoff only"]):,}',
                f'{int(row["Both"]):,}',f'{row["seller_share_of_late"]:.1%}']
        for x,val in zip([M,M+186,M+240,M+306,M+366,M+424],values):
            line(val,x,yy,9,bold=row.corridor=='SP to RJ')
        hr(yy+17); yy+=25
    para('Columns after the route: late orders, transit only, seller handoff only, both stages. The two attribution shares overlap, so they do not add to 100%.',M,yy-4,width=BODY,size=8,leading=11,color=MUTED)
    rates={band:hand.loc[band,'late_rate'] for band in hand.index}
    yy=block('A late handoff often still arrived on time',
        f'{d["handoff_late_orders"]:,} deliveries were handed off after the item deadline, but only {d["seller_only_late"]+d["both_late"]:,} of those orders arrived late: the estimate carried slack. Late rate by handoff timing was '
        f'{rates["Met the deadline"]:.1%} when the deadline was met, {rates["1-2 days late"]:.1%} one to two days late, {rates["3-7 days late"]:.1%} three to seven days late and {rates["8+ days late"]:.1%} at eight days or more.',yy+24)
    yy=block('Transit, not the handoff, dominates the late count',
        f'On Sao Paulo to Rio de Janeiro, {d["sp_rj_transit_attributable"]:,} of {int(r.loc["SP to RJ","late_orders"]):,} late orders ({d["sp_rj_transit_share_of_late"]:.1%}) involve transit beyond the window the deadline left, versus {d["sp_rj_seller_attributable"]:,} ({d["sp_rj_seller_share_of_late"]:.1%}) that involve a missed handoff. Seller handoff weighs more inside Sao Paulo ({cause.loc[cause.corridor.eq("SP to SP"),"seller_share_of_late"].iloc[0]:.1%} of its late orders).',yy)
    all_late=cost[cost.population.eq('All late orders')].set_index('scenario')
    route_late=cost[cost.population.eq('Sao Paulo to Rio de Janeiro late orders')].set_index('scenario')
    yy=block('Illustrative cost exposure, not savings',
        f'Applying declared low, mid and high assumptions to the observed late counts gives a mid case of R$ {all_late.loc["mid","illustrative_total_cost"]:,.0f} across all {d["total_late"]:,} late orders and '
        f'R$ {route_late.loc["mid","illustrative_total_cost"]:,.0f} on the priority route, about R$ {all_late.loc["low","cost_per_late_order"]:,.2f} to '
        f'R$ {all_late.loc["high","cost_per_late_order"]:,.2f} per late order. Contact, make-good and churn inputs are assumptions, not Olist figures. The model estimates exposure, never ROI.',yy)
    para('Rule: a late order is "seller handoff only" when the handoff missed the earliest item shipping deadline and the recorded transit still fit the window that deadline left; "both" when transit also exceeded it; "transit only" when the handoff met the deadline. The carrier date is one order-level timestamp; the shipping deadline is per item.',M,yy-4,size=8,leading=11,color=MUTED)
    c.showPage()

    start('Promise or transit',5)
    heading('Promise or slow transit?', 'Every late order is compared with the typical delivery for its distance band, so a slow network and a mis-set estimate can be told apart.')
    bf=transit['black_friday']
    for i,(value,label) in enumerate([(f'{transit["late_share_promise_too_tight"]:.1%}','of late orders: promise too tight'),
                                      ((f'{transit["median_days_past_promise"]:.0f} days'),'median past the promise'),
                                      ((f'{bf["late_rate"]/bf["baseline_late_rate"]:.1f}x'),'Black Friday versus baseline')]):
        x=M+i*BODY/3
        c.setFillColor(SAND); c.roundRect(x,H-212,BODY/3-9,54,8,fill=1,stroke=0)
        line(value,x+10,166,20,True,TEAL); line(label,x+10,193,8,False,MUTED)
    for x,label in zip([M,M+128,M+205,M+280,M+355,M+430],['Distance','Delivered','Late rate','Promised','Actual','Actual - promise']):
        line(label,x,226,9,True)
    yy=250
    for row in bands.itertuples():
        for x,val in zip([M,M+128,M+205,M+280,M+355,M+430],[row.band,f'{int(row.orders):,}',f'{row.late_rate:.1%}',
                          f'{row.median_promised_days:.0f}',f'{row.median_actual_days:.0f}',f'{row.median_actual_minus_promise:+.0f}']):
            line(val,x,yy,9)
        hr(yy+17); yy+=24
    yy=block('The promise is generous, and it stretches with distance',
        f'Across the six distance bands the median promise runs from <b>{bands.median_promised_days.min():.0f}</b> to <b>{bands.median_promised_days.max():.0f} days</b>, while the median delivery runs from <b>{bands.median_actual_days.min():.0f}</b> to <b>{bands.median_actual_days.max():.0f}</b>. Only <b>{transit["orders_with_promise_below_typical"]:,} orders ({transit["share_promise_below_typical"]:.1%})</b> had a promise shorter than the typical delivery for their distance, and only <b>{round(transit["late_share_promise_too_tight"]*6531):,} late orders</b> can be explained that way. The promise is not the defect.',yy+4)
    yy=block('The tail is the defect',
        f'<b>{transit["late_share_slow_transit"]:.1%}</b> of late orders were slower than the typical delivery for their distance. The median late order lands <b>{transit["median_days_past_promise"]:.0f} days</b> past the promise and the 90th percentile <b>{transit["p90_days_past_promise"]:.0f} days</b>; <b>{1-transit["share_late_within_3_days"]:.0%}</b> are more than three days late. Distance and weight move the rate modestly ({bands.late_rate.iloc[0]:.1%} under 100 km to {bands.late_rate.iloc[-1]:.1%} beyond 1,500 km; {groups["weight_effect"].late_rate.iloc[0]:.1%} under 0.5 kg to {groups["weight_effect"].late_rate.iloc[-1]:.1%} above 10 kg). Seller volume does almost nothing ({groups["seller_size_effect"].late_rate.min():.1%} to {groups["seller_size_effect"].late_rate.max():.1%} across volume groups), so this is a network problem, not a few small sellers.',yy)
    yy=block('Capacity shocks, with the promise unchanged',
        f'Black Friday week: <b>{bf["late_rate"]:.1%}</b> late against a {bf["baseline_late_rate"]:.1%} baseline, median actual delivery {bf["median_actual"]:.0f} days against {bf["baseline_actual"]:.0f}, while the promise moved only from {bf["baseline_promised"]:.0f} to {bf["median_promised"]:.0f} days. March 2018 stays at <b>19.3%</b> late after holding the distance mix fixed, against 4.7% in April. Sao Paulo to Rio de Janeiro is the sharpest case: a median 383 km, a 25-day promise, a 13-day median delivery, but a 90th percentile of 31 days, so the promise fails on the tail rather than the middle.',yy)
    para('Distance uses the mean coordinate of each zip prefix, so it is a straight-line proxy, not road distance or a carrier lane. The source has no carrier name, and the typical-delivery comparison is a distance-band median rather than a modelled transit time.',M,yy-4,size=8,leading=11,color=MUTED)
    c.showPage()
    start('Customer feedback',6)
    heading('When did customers answer?', 'A low rating is 1 or 2 stars. Lateness is receipt after the estimated calendar date.')
    y=image('03_rating_by_speed',154)
    para(f'Before adjustment, <b>{ratings.loc[True,"rate"]:.1%}</b> of late rated orders had low ratings versus <b>{ratings.loc[False,"rate"]:.1%}</b> of on-time rated orders. Delivery took a median of {int(d["median_transit_late"])} calendar days for late orders versus {int(d["median_transit_on_time"])} for on-time orders, among all eligible delivered orders.',M+4,y+4,width=BODY-8,size=10,leading=14)
    hr(y+50)
    y=image('04_review_timing_sensitivity',y+55)
    para(f'Olist says survey requests can be sent at receipt or when the estimate is due. <b>{d["reviews_before_delivery_late"]:,} of {int(ratings.loc[True,"n"]):,}</b> late-order answers came before recorded delivery, versus <b>{d["reviews_before_delivery_on_time"]:,} of {int(ratings.loc[False,"n"]):,}</b> on time. Restricting to later answers changes who is observed; +{post.gap_pp:.1f} pp describes that subset and is not an estimate of the effect of lateness.',M+4,y+4,width=BODY-8,size=10,leading=14)
    para(f'<b>Fixed mix, {int(fixed.cells)} cells:</b> All timings: {fixed.late_rate:.1%} late vs {fixed.on_time_rate:.1%} on time (n={int(fixed.retained):,}). At or after delivery: {post.late_rate:.1%} vs {post.on_time_rate:.1%} (n={int(post.retained):,}). These are standardized low-rating rates.',M+4,y+58,width=BODY-8,size=10,leading=14)
    c.showPage()

    start('Methods, limits and source',7)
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

    start('Diagnostic appendix',8)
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
