import json
import unittest
from pathlib import Path
import pandas as pd
from src.transit_drivers import haversine, standardized

ROOT=Path(__file__).resolve().parents[1]


class TransitDriverTest(unittest.TestCase):
    def test_haversine_matches_known_distance(self):
        # Sao Paulo to Rio de Janeiro is about 360 km.
        distance=haversine(-23.55,-46.63,-22.91,-43.17)
        self.assertAlmostEqual(distance,360,delta=12)

    def test_standardized_rate_holds_the_distance_mix_fixed(self):
        def block(group,band,n,late):
            return pd.DataFrame({'late':[1]*late+[0]*(n-late),'band':[band]*n,'group':[group]*n})
        frame=pd.concat([block('short','near',180,36),block('short','far',60,36),
                         block('long','near',60,24),block('long','far',180,72)],ignore_index=True)
        result=standardized(frame,'group').set_index('group')
        # Raw short rate is 30%, but the overall distance mix puts equal weight on near and far.
        self.assertAlmostEqual(result.loc['short','late_rate'],0.40)
        self.assertAlmostEqual(result.loc['long','late_rate'],0.40)
        self.assertEqual(int(result.loc['short','orders']),240)

    def test_published_driver_outputs_are_consistent(self):
        summary=json.loads((ROOT/'output'/'transit_summary.json').read_text())
        bands=pd.read_csv(ROOT/'output'/'transit_bands.csv')
        causes=pd.read_csv(ROOT/'output'/'transit_causes.csv').set_index('cause')
        routes=pd.read_csv(ROOT/'output'/'route_promise.csv')
        self.assertGreater(summary['share_with_distance'],0.95)
        self.assertEqual(int(bands.orders.sum()),summary['orders_with_distance'])
        self.assertEqual(int(causes.orders.sum()),6531)
        # The promise is generous: median delivery sits far inside it in every distance band.
        self.assertTrue((bands.median_actual_days<bands.median_promised_days).all())
        # Late rate rises with distance.
        self.assertEqual(list(bands.late_rate),sorted(bands.late_rate))
        self.assertAlmostEqual(summary['late_share_slow_transit'],float(causes.loc['Slow transit','share_of_late']))
        self.assertLess(summary['late_share_promise_too_tight'],0.02)
        self.assertGreater(summary['median_days_past_promise'],3)
        self.assertEqual(summary['black_friday']['orders'],4657)
        self.assertGreater(summary['black_friday']['late_rate'],2*summary['black_friday']['baseline_late_rate'])
        # Every published route keeps a promise percentile equal to its on-time rate.
        self.assertTrue(((1-routes.late_rate-routes.promise_percentile).abs()<1e-9).all())
        self.assertGreaterEqual(routes.orders.min(),250)

if __name__=='__main__': unittest.main()
