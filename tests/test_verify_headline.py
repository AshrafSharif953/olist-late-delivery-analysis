import unittest

import pandas as pd

from src.verify_headline import headline


class HeadlineTest(unittest.TestCase):
    def test_rates_and_route_cell(self):
        orders = pd.DataFrame({
            'late': [True, False, False, True],
            'geo': ['Interstate', 'Interstate', 'Ambiguous', 'Interstate'],
            'seller_state': ['SP', 'SP', 'SP', 'BA'],
            'customer_state': ['RJ', 'RJ', 'RJ', 'MG'],
        })
        found = headline(orders)
        self.assertEqual(found['delivered orders'], 4)
        self.assertEqual(found['late orders'], 2)
        self.assertEqual(found['late rate'], 50.0)
        # The ambiguous order stays in the totals but leaves the assigned-route rows.
        self.assertEqual(found['assigned-route delivered'], 3)
        self.assertEqual(found['assigned-route late'], 2)
        self.assertEqual(found['assigned-route late rate'], 66.67)
        self.assertEqual(found['SP -> RJ delivered'], 2)
        self.assertEqual(found['SP -> RJ late'], 1)
        self.assertEqual(found['SP -> RJ late rate'], 50.0)

    def test_empty_route_cell_is_zero_not_an_error(self):
        orders = pd.DataFrame({
            'late': [False],
            'geo': ['Interstate'],
            'seller_state': ['BA'],
            'customer_state': ['MG'],
        })
        found = headline(orders)
        self.assertEqual(found['SP -> RJ delivered'], 0)
        self.assertEqual(found['SP -> RJ late rate'], 0.0)


if __name__ == '__main__':
    unittest.main()
