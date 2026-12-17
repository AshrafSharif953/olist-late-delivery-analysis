import unittest

from src.executive_brief import figures, load


class BriefFiguresTest(unittest.TestCase):
    """The brief is generated from output/, so its figures must still derive cleanly."""

    def test_figures_still_match_the_published_brief(self):
        f = figures(load())
        self.assertEqual(f['delivered'], '96,203')
        self.assertEqual(f['late'], '6,531')
        self.assertEqual(f['late_rate'], '6.8%')
        self.assertEqual(f['filter_sp_rj'], '8,111 / 1,152 / 14.2%')
        self.assertEqual(f['filter_march'], '7,003 / 1,328 / 19.0%')


if __name__ == '__main__':
    unittest.main()
