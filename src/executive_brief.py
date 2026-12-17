"""Build powerbi/v2/EXECUTIVE_BRIEF.pdf from the published outputs.

    python -m src.executive_brief

The brief is generated from `output/` and `powerbi/v2/quality_report.json` only, so it
cannot drift from the analysis. Every figure is checked against the value the previous
brief carried; a mismatch stops the build instead of publishing a different number.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output'
TARGET = ROOT / 'powerbi' / 'v2' / 'EXECUTIVE_BRIEF.pdf'

W, H = A4
M = 46.0
INK = (0x25 / 255, 0x1F / 255, 0x21 / 255)
MUTED = (0x58 / 255, 0x52 / 255, 0x54 / 255)
TEAL = (0x27 / 255, 0x6E / 255, 0x61 / 255)
LINE = (0xEA / 255, 0xE9 / 255, 0xEA / 255)
SOFT = (0xEA / 255, 0xF4 / 255, 0xF0 / 255)
FOOTER = 'Olist / Kaggle | Historical independent portfolio case | CC BY-NC-SA 4.0'

# Values the previous edition of this brief published. The build fails if any derived
# figure no longer matches, so regenerating cannot quietly change the brief's content.
PUBLISHED = {
    'delivered': '96,203', 'late': '6,531', 'late_rate': '6.8%',
    'sp_rj': '1,152 of 8,111 late (14.2%)', 'sp_rj_shares': '8.5% of assigned deliveries and 17.6% of assigned late deliveries',
    'sp_sp': 'more late deliveries (1,427) at a lower 4.7% rate',
    'matched': '3.5% late in 2017 (769/21,997) versus 7.7% in 2018 (4,078/52,777), a +4.2',
    'march': '19.0%', 'review': '22.9 percentage points', 'review_post': '2.8 with answers at or after recorded',
    'review_cells': '66 delivery-day-by-quarter cells',
    'handoff_share': '22.3%', 'transit_share': '87.4%', 'handoff_late_share': '5.7%',
    'handoff_orders': '5,447', 'handoff_seller': '1,457',
    'handoff_bands': '5.6% when the deadline was met, 15.0% one to two days late, 26.5% three to seven days late and 67.7% at eight days or more',
    'sp_rj_transit': '1,081 of 1,152 late orders (93.8%)', 'sp_rj_seller': '177 (15.4%)',
    'sp_sp_seller': '34.0%',
    'cost_total': 'R$ 9,314, mid R$ 33,827, high R$ 84,273', 'cost_per_order': 'R$ 1.43 to R$ 12.90',
    'cost_route': 'R$ 6,001',
    'filter_all': '96,203 / 6,531 / 6.8%', 'filter_sp_rj': '8,111 / 1,152 / 14.2%',
    'filter_march': '7,003 / 1,328 / 19.0%',
}


def check(key, value):
    expected = PUBLISHED[key]
    if expected not in value:
        raise SystemExit(f'{key}: derived "{value}" does not contain published "{expected}"')
    return value


def pct(value, digits=1):
    return f'{100 * value:.{digits}f}%'


def num(value):
    return f'{value:,}'


def load():
    summary = json.loads((OUT / 'summary.json').read_text())
    quality = json.loads((ROOT / 'powerbi' / 'v2' / 'quality_report.json').read_text())
    data = dict(
        summary=summary, quality=quality,
        routes=pd.read_csv(OUT / 'routes.csv'),
        monthly=pd.read_csv(OUT / 'monthly.csv'),
        handoff=pd.read_csv(OUT / 'handoff_lateness.csv'),
        causes=pd.read_csv(OUT / 'delay_causes.csv'),
        sensitivity=pd.read_csv(OUT / 'sensitivity.csv'),
        cost=pd.read_csv(OUT / 'cost_sensitivity.csv'),
        assumptions=pd.read_csv(OUT / 'cost_assumptions.csv'),
    )
    return data


def figures(d):
    s, q = d['summary'], d['quality']
    routes = d['routes'].set_index('corridor')
    causes = d['causes'].set_index('corridor')
    handoff = d['handoff'].set_index('band')
    cases = {c['name']: c for c in q['replay']['cases']}
    cost = d['cost'].set_index(['population', 'scenario'])
    sensitivity = d['sensitivity'].set_index('specification')
    f = {}
    f['delivered'] = check('delivered', num(s['total_delivered']))
    f['late'] = check('late', num(s['total_late']))
    f['late_rate'] = check('late_rate', pct(s['total_late'] / s['total_delivered']))
    f['sp_rj'] = check('sp_rj', f"{num(routes.loc['SP to RJ', 'late_orders'])} of "
                                  f"{num(routes.loc['SP to RJ', 'orders'])} late "
                                  f"({pct(routes.loc['SP to RJ', 'late_rate'])})")
    f['sp_rj_shares'] = check('sp_rj_shares',
                              f"{pct(routes.loc['SP to RJ', 'share_of_assigned_orders'])} of assigned deliveries and "
                              f"{pct(routes.loc['SP to RJ', 'share_of_assigned_late'])} of assigned late deliveries")
    f['sp_sp'] = check('sp_sp', f"more late deliveries ({num(routes.loc['SP to SP', 'late_orders'])}) "
                                f"at a lower {pct(routes.loc['SP to SP', 'late_rate'])} rate")
    a, b = cases['Jan-Aug 2017'], cases['Jan-Aug 2018']
    f['matched'] = check('matched', f"{pct(a['late_rate'])} late in 2017 ({num(a['late'])}/{num(a['orders'])}) versus "
                                    f"{pct(b['late_rate'])} in 2018 ({num(b['late'])}/{num(b['orders'])}), a "
                                    f"+{100 * (b['late_rate'] - a['late_rate']):.1f}")
    march = d['monthly'].set_index('month').loc['2018-03']
    f['march'] = check('march', pct(march['late_rate']))
    all_timings = sensitivity.loc['All review timings on post-delivery support']
    after = sensitivity.loc['Only reviews answered after delivery']
    f['review'] = check('review', f"{all_timings['gap_pp']:.1f} percentage points")
    f['review_post'] = check('review_post', f"{after['gap_pp']:.1f} with answers at or after recorded")
    f['review_cells'] = check('review_cells', f"{int(all_timings['cells'])} delivery-day-by-quarter cells")
    f['handoff_share'] = check('handoff_share', pct(s['seller_share_of_late']))
    f['transit_share'] = check('transit_share', pct(s['transit_share_of_late']))
    f['handoff_late_share'] = check('handoff_late_share', pct(s['handoff_late_share_of_delivered']))
    f['handoff_orders'] = check('handoff_orders', num(s['handoff_late_orders']))
    f['handoff_seller'] = check('handoff_seller', num(s['seller_attributable_late']))
    f['handoff_bands'] = check('handoff_bands',
                               f"{pct(handoff.loc['Met the deadline', 'late_rate'])} when the deadline was met, "
                               f"{pct(handoff.loc['1-2 days late', 'late_rate'])} one to two days late, "
                               f"{pct(handoff.loc['3-7 days late', 'late_rate'])} three to seven days late and "
                               f"{pct(handoff.loc['8+ days late', 'late_rate'])} at eight days or more")
    f['sp_rj_transit'] = check('sp_rj_transit', f"{num(s['sp_rj_transit_attributable'])} of "
                                                 f"{num(routes.loc['SP to RJ', 'late_orders'])} late orders "
                                                 f"({pct(s['sp_rj_transit_share_of_late'])})")
    f['sp_rj_seller'] = check('sp_rj_seller', f"{num(s['sp_rj_seller_attributable'])} "
                                              f"({pct(s['sp_rj_seller_share_of_late'])})")
    f['sp_sp_seller'] = check('sp_sp_seller', pct(causes.loc['SP to SP', 'seller_share_of_late']))
    low, mid, high = [cost.loc[('All late orders', k)] for k in ('low', 'mid', 'high')]
    f['cost_total'] = check('cost_total', f"Low R$ {low['illustrative_total_cost']:,.0f}, mid "
                                          f"R$ {mid['illustrative_total_cost']:,.0f}, high "
                                          f"R$ {high['illustrative_total_cost']:,.0f}")
    f['cost_per_order'] = check('cost_per_order', f"R$ {low['cost_per_late_order']:.2f} to "
                                                  f"R$ {high['cost_per_late_order']:.2f}")
    f['cost_route'] = check('cost_route', f"R$ {cost.loc[('Sao Paulo to Rio de Janeiro late orders', 'mid'), 'illustrative_total_cost']:,.0f}")
    f['filter_all'] = check('filter_all', f"{num(cases['All delivered']['orders'])} / "
                                          f"{num(cases['All delivered']['late'])} / "
                                          f"{pct(cases['All delivered']['late_rate'])}")
    f['filter_sp_rj'] = check('filter_sp_rj', f"{num(cases['Seller SP and customer RJ']['orders'])} / "
                                              f"{num(cases['Seller SP and customer RJ']['late'])} / "
                                              f"{pct(cases['Seller SP and customer RJ']['late_rate'])}")
    f['filter_march'] = check('filter_march', f"{num(cases['March 2018 purchases']['orders'])} / "
                                              f"{num(cases['March 2018 purchases']['late'])} / "
                                              f"{pct(cases['March 2018 purchases']['late_rate'])}")
    f['cases'] = cases
    f['flags'] = q['review_and_outlier_flags']
    f['missing'] = q['missing_by_column']
    f['replay'] = q['replay']
    f['assumptions'] = d['assumptions']
    return f


# ---------- drawing helpers ----------

BODY, LEAD, HEAD, TITLE, STAT = 10.2, 14.4, 10.6, 27, 30


def wrap(c, x, y, text, width, font='Helvetica', size=BODY, color=INK, leading=LEAD):
    c.setFont(font, size)
    c.setFillColorRGB(*color)
    for line in simpleSplit(text, font, size, width):
        c.drawString(x, y, line)
        y -= leading
    return y


def eyebrow(c, text):
    c.setFont('Helvetica-Bold', 8.2)
    c.setFillColorRGB(*TEAL)
    c.drawString(M, H - 62, text.upper())
    c.setStrokeColorRGB(*TEAL)
    c.setLineWidth(1.4)
    c.line(M, H - 70, M + 34, H - 70)
    return H - 96


def title(c, y, text, size=TITLE):
    c.setFont('Helvetica-Bold', size)
    c.setFillColorRGB(*INK)
    c.drawString(M, y, text)
    return y - 24


def stats(c, y, items):
    c.setStrokeColorRGB(*LINE)
    c.setLineWidth(0.8)
    c.line(M, y, W - M, y)
    y -= 26
    column = (W - 2 * M) / len(items)
    for index, (value, label) in enumerate(items):
        x = M + index * column
        c.setFont('Helvetica-Bold', STAT)
        c.setFillColorRGB(*TEAL)
        c.drawString(x, y, value)
        c.setFont('Helvetica', 9)
        c.setFillColorRGB(*MUTED)
        for offset, line in enumerate(simpleSplit(label, 'Helvetica', 9, column - 18)):
            c.drawString(x, y - 15 - offset * 11.5, line)
    y -= 44
    c.setStrokeColorRGB(*LINE)
    c.line(M, y, W - M, y)
    return y - 22


def section(c, y, heading, body, width=None):
    width = width or (W - 2 * M)
    c.setFont('Helvetica-Bold', HEAD)
    c.setFillColorRGB(*TEAL)
    c.drawString(M, y, heading)
    y -= 15.5
    return wrap(c, M, y, body, width)


def callout(c, y, text, label='Decision: '):
    width = W - 2 * M - 28
    lines = simpleSplit(label + text, 'Helvetica', BODY, width)
    height = len(lines) * LEAD + 22
    c.setFillColorRGB(*SOFT)
    c.rect(M, y - height + 8, W - 2 * M, height, stroke=0, fill=1)
    c.setFillColorRGB(*INK)
    c.setFont('Helvetica-Bold', BODY)
    c.drawString(M + 14, y - 11, label.strip())
    c.setFont('Helvetica', BODY)
    offset = 14 + c.stringWidth(label, 'Helvetica-Bold', BODY)
    for index, line in enumerate(lines):
        c.drawString(M + (offset if index == 0 else 14), y - 11 - index * LEAD,
                     line[len(label):] if index == 0 and line.startswith(label) else line)
    return y - height - 10


def table(c, y, headers, rows, widths, align=None):
    align = align or ['left'] + ['right'] * (len(headers) - 1)
    x0 = M
    c.setFont('Helvetica-Bold', 9)
    c.setFillColorRGB(*INK)
    x = x0
    for head, width, how in zip(headers, widths, align):
        if how == 'right':
            c.drawRightString(x + width, y, head)
        else:
            c.drawString(x, y, head)
        x += width
    y -= 7
    c.setStrokeColorRGB(*TEAL)
    c.setLineWidth(0.9)
    c.line(x0, y, x0 + sum(widths), y)
    y -= 15
    c.setFont('Helvetica', 9.2)
    for row in rows:
        x = x0
        for cell, width, how in zip(row, widths, align):
            c.setFillColorRGB(*INK)
            if how == 'right':
                c.drawRightString(x + width, y, cell)
            else:
                c.drawString(x, y, cell)
            x += width
        y -= 6
        c.setStrokeColorRGB(*LINE)
        c.setLineWidth(0.6)
        c.line(x0, y, x0 + sum(widths), y)
        y -= 9.5
    return y - 8


def footer(c, page):
    c.setStrokeColorRGB(*LINE)
    c.setLineWidth(0.8)
    c.line(M, 58, W - M, 58)
    c.setFont('Helvetica', 7.4)
    c.setFillColorRGB(*MUTED)
    c.drawString(M, 44, FOOTER)
    c.drawRightString(W - M, 44, f'0{page} / 03')


def new_page(c, eyebrow_text, title_text, lede, lede_width=None):
    y = eyebrow(c, eyebrow_text)
    y = title(c, y, title_text)
    return wrap(c, M, y, lede, lede_width or (W - 2 * M - 60), size=10.4, color=MUTED, leading=15) - 8


def build(path=TARGET):
    d = load()
    f = figures(d)
    c = canvas.Canvas(str(path), pagesize=A4)
    c.setTitle('Olist Delivery Intelligence 2.0 | Executive brief and validation')
    c.setAuthor('Ashraf Sherif')
    c.setSubject('Independent historical case study, January 2017 to August 2018')

    # ---------- page 1 ----------
    y = new_page(c, 'Olist Delivery Intelligence 2.0 / Executive brief', 'Where to start the audit',
                 'Brazilian e-commerce purchase cohorts, January 2017 to August 2018. Historical data only; '
                 'independent case study.')
    y = stats(c, y - 8, [(f['delivered'], 'eligible delivered orders'),
                         (f['late'], 'late deliveries'),
                         (f['late_rate'], 'late by calendar date')])
    y = callout(c, y - 2, 'Audit Sao Paulo to Rio de Janeiro first if recent comparable cohorts still show high '
                          'late volume and rate, then work the transit leg rather than seller handoff, which '
                          'explains far fewer late orders.')
    y = section(c, y - 4, '01 / High counts and high rates point to different routes',
                f"Sao Paulo to Rio de Janeiro was {f['sp_rj']}. It represented {f['sp_rj_shares']}. "
                f"Within Sao Paulo had {f['sp_sp']}. Route attribution uses seller state as a proxy.") - 13
    y = section(c, y, '02 / Compare the same calendar coverage',
                f"January through August was {f['matched']} percentage-point change. The 2018 March purchase "
                f"cohort peaked at {f['march']}. The data does not identify the cause.") - 13
    y = section(c, y, '03 / The review gap depends on when customers answered',
                f"On the same {f['review_cells']} and weights, the low-rating gap for late versus on-time orders "
                f"was {f['review']} with all answer timings and {f['review_post']} delivery. Restriction changes "
                "who is observed; neither figure is a causal effect.") - 13
    section(c, y, 'What to measure next',
            'Pull the recent checkout estimate and any revisions, seller handoff and carrier scans for the '
            'priority route. Show volume and rate together, and separate the handoff leg from the transit leg. '
            'Use separately timed feedback for customer experience and for service recovery. No savings or ROI '
            'is estimated.')
    footer(c, 1)
    c.showPage()

    # ---------- page 2 ----------
    y = new_page(c, 'Olist Delivery Intelligence 2.0 / Delay causes', 'Why orders arrived late',
                 'Each late order is split by the stage that missed its own deadline. A stated counterfactual '
                 'rule, not a causal finding.')
    y = stats(c, y - 8, [(f['handoff_share'], 'of late orders involve a late handoff'),
                         (f['transit_share'], 'involve transit beyond the window'),
                         (f['handoff_late_share'], 'of deliveries were handed off late')])
    y = section(c, y - 2, 'A late handoff usually still arrived on time',
                f"{f['handoff_orders']} deliveries were handed off after the earliest item shipping deadline, but "
                f"only {f['handoff_seller']} of those arrived late: the estimate carried slack. The late rate was "
                f"{f['handoff_bands']}.") - 13
    y = section(c, y, 'Transit dominates the late count, and more so on the priority route',
                f"Sao Paulo to Rio de Janeiro: {f['sp_rj_transit']} involve transit beyond the window the deadline "
                f"left, against {f['sp_rj_seller']} with a missed handoff. Inside Sao Paulo the seller share is "
                f"{f['sp_sp_seller']}, so the mix differs by corridor. Seller state is an origin proxy, not a "
                "warehouse.") - 16

    c.setFont('Helvetica-Bold', HEAD)
    c.setFillColorRGB(*TEAL)
    c.drawString(M, y, 'Illustrative cost exposure, not savings')
    y -= 18
    rows = []
    for _, row in f['assumptions'].iterrows():
        def show(value):
            if 'BRL' in row['parameter']:
                return f'R$ {value:,.2f}' if float(value) % 1 else f'R$ {float(value):,.0f}'
            return f'{float(value):.0%}'
        rows.append((row['parameter'], show(row['low']), show(row['mid']), show(row['high'])))
    widths = [W - 2 * M - 3 * 78, 78, 78, 78]
    y = table(c, y, ['Assumption', 'Low', 'Mid', 'High'], rows, widths) - 6
    c.setFont('Helvetica-Bold', HEAD)
    c.setFillColorRGB(*TEAL)
    c.drawString(M, y, 'Resulting exposure, all late orders')
    y = wrap(c, M, y - 15.5,
             f"{f['cost_total']} across {f['late']} late orders, or {f['cost_per_order']} per late order. On the "
             f"priority route the mid case is {f['cost_route']}.", W - 2 * M) - 8
    wrap(c, M, y,
         'Every input above is an assumption written for this case; none comes from Olist. The model reports '
         'exposure, not savings, avoided cost or return on investment, and the mid case is not a forecast. Full '
         'rule and assumptions in the repository.', W - 2 * M, size=8, color=MUTED, leading=11.5)
    footer(c, 2)
    c.showPage()

    # ---------- page 3 ----------
    y = new_page(c, 'Olist Delivery Intelligence 2.0 / Validation', 'What was checked',
                 'Order-grain data was checked offline, and the project was opened in Power BI Desktop on '
                 '17 December 2026 with the totals below matching. DAX evaluation, drillthrough and visual '
                 'rendering were not separately recorded.')
    flags, missing, replay = f['flags'], f['missing'], f['replay']
    y = section(c, y - 2, 'One order per row',
                f"{f['delivered']} unique synthetic keys. The validator rejects impossible ISO dates, reversed "
                'events, unknown route keys, conflicting status, day-count or delay-cause labels, and scores '
                'outside 1-5. Zero critical violations and zero missing required cells remained in the fixed '
                'extract.') - 13
    y = section(c, y, 'Missing values and outliers are visible',
                f"{num(missing['Review Score'])} missing review scores stay blank; "
                f"{num(flags['unassigned_origin_retained'])} origins are unassigned and excluded only from "
                f"assigned-route calculations; {num(flags['blank_carrier_dates_retained'])} order has no carrier "
                f"date and is labelled Unknown. {num(flags['delivery_over_90_days_retained'])} deliveries took over "
                f"90 calendar days, maximum {num(flags['max_calendar_delivery_days'])}. "
                f"{num(flags['more_than_30_days_past_estimate_retained'])} were over 30 days past estimate. "
                f"{'Two' if flags['carrier_before_purchase_retained'] == 2 else num(flags['carrier_before_purchase_retained'])} "
                f"orders record a handoff before purchase and {num(flags['delivery_before_carrier_retained'])} a "
                'delivery before the handoff; all are flagged, not deleted.') - 13
    y = section(c, y, 'Filter scenarios match the published aggregates',
                f"Independent SQLite replay reproduced all {num(replay['actual_cells'])} month-route cells, all "
                f"{num(replay['route_cause_cells'])} route stage cells and "
                f"{len(replay['cases'])} filter scenarios. The first two rows were confirmed in Power BI Desktop "
                'on 17 December 2026; the rest are replay expectations.') - 14

    cases = f['cases']
    empty = next(case for case in replay['cases'] if case['late_rate'] is None)
    rows = []
    for label, key in [('All delivered', 'All delivered'),
                       ('Seller SP / customer RJ', 'Seller SP and customer RJ'),
                       ('March 2018 purchases', 'March 2018 purchases'),
                       ('Late status only', 'Late status only'),
                       ('Seller-attributable late', 'Seller-attributable late orders'),
                       ('Transit-attributable late', 'Transit-attributable late orders')]:
        case = cases[key]
        rows.append((label, num(case['orders']), num(case['late']), pct(case['late_rate'])))
    rows.append(('Empty filter intersection', num(empty['orders']), num(empty['late']), 'Blank'))
    widths = [W - 2 * M - 3 * 84, 84, 84, 84]
    y = table(c, y, ['Filter example', 'Delivered', 'Late', 'Rate'], rows, widths) - 10

    y = section(c, y, 'Optional acceptance check',
                'To re-run it: open the PBIP, select the local fact CSV, and refresh. Verify the figures above with '
                'the relevant slicers, check the Delay Causes cards, then right-click an assigned route and confirm '
                'Order Detail receives it. Check the Back button and chart layouts before using screenshots. The '
                'repo mockups are illustrations, not screenshots.') - 6
    wrap(c, M, y,
         'Source: Brazilian E-Commerce Public Dataset by Olist. See the repository for formulas, column '
         'descriptions, the attribution rule, full limitations and the quality log.', W - 2 * M,
         size=8, color=MUTED, leading=11.5)
    footer(c, 3)
    c.save()
    return path


if __name__ == '__main__':
    print(f'wrote {build()}')
