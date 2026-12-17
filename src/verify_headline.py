"""Check the published headline numbers straight from the five source CSVs.

Run from the project directory after extracting the pinned Kaggle files into `raw/`:

    python -m src.verify_headline

It prints the cohort totals and the São Paulo to Rio de Janeiro cell, compares them with
the published case, and exits non-zero if anything differs. No Power BI Desktop, no
notebook and no saved intermediate file is involved: the numbers come from the raw CSVs
through the same cohort rules the rest of the analysis uses.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from src.analyze import make_cohort, read_tables
except ModuleNotFoundError:  # running as a plain script rather than a module
    from analyze import make_cohort, read_tables

# Values published in README.md, EXECUTIVE_SUMMARY.md and output/summary.json.
PUBLISHED = {
    'delivered orders': 96203,
    'late orders': 6531,
    'late rate': 6.8,
    'assigned-route delivered': 95696,
    'assigned-route late': 6528,
    'assigned-route late rate': 6.82,
    'SP -> RJ delivered': 8111,
    'SP -> RJ late': 1152,
    'SP -> RJ late rate': 14.2,
}


def headline(orders):
    delivered = len(orders)
    late = int(orders.late.sum())
    assigned = orders[orders.geo.ne('Ambiguous')]
    route_delivered, route_late = len(assigned), int(assigned.late.sum())
    cell = assigned[assigned.seller_state.eq('SP') & assigned.customer_state.eq('RJ')]
    return {
        'delivered orders': delivered,
        'late orders': late,
        'late rate': round(100 * late / delivered, 1),
        'assigned-route delivered': route_delivered,
        'assigned-route late': route_late,
        'assigned-route late rate': round(100 * route_late / route_delivered, 2),
        'SP -> RJ delivered': len(cell),
        'SP -> RJ late': int(cell.late.sum()),
        'SP -> RJ late rate': round(100 * cell.late.sum() / len(cell), 1) if len(cell) else 0.0,
    }


RATE_DECIMALS = {'late rate': 1, 'assigned-route late rate': 2, 'SP -> RJ late rate': 1}


def format_row(label, value):
    if label.endswith('rate'):
        shown = f'{value:,.{RATE_DECIMALS[label]}f}%'
    elif isinstance(value, float):
        shown = f'{value:,.2f}'
    else:
        shown = f'{value:,}'
    return f'  {label:<28}{shown:>12}'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=Path('raw'),
                        help='directory holding the five olist_*_dataset.csv files')
    parser.add_argument('--allow-source-changes', action='store_true',
                        help='skip the pinned SHA-256 check; for exploration, not for verifying this case')
    args = parser.parse_args()

    tables, hashes = read_tables(args.data)
    if not args.allow_source_changes:
        pinned = json.loads((Path(__file__).resolve().parents[1] / 'data_manifest.json').read_text())
        changed = [name for name in hashes if hashes[name] != pinned.get(name)]
        if changed:
            raise SystemExit(
                'Source fingerprints differ from data_manifest.json: '
                + ', '.join(changed)
                + '. This check verifies the pinned snapshot only. Inspect the new release first, '
                  'or pass --allow-source-changes to compare a different one.'
            )
    orders, _, _ = make_cohort(tables)
    orders = orders.assign(late=orders.delay_days.gt(0))
    found = headline(orders)

    print('Olist late-delivery case: headline numbers from the five source CSVs')
    print()
    for label, value in found.items():
        print(format_row(label, value))
    print()

    mismatches = [label for label, value in found.items() if value != PUBLISHED[label]]
    if mismatches:
        print('Does not match the published case: ' + ', '.join(mismatches))
        print('Published values:')
        for label in mismatches:
            print(format_row(label, PUBLISHED[label]))
        raise SystemExit(1)
    print(f'All {len(found)} values match the published case.')


if __name__ == '__main__':
    main()
