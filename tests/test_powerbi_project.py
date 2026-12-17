"""Checks for project completeness without a Power BI Desktop installation."""
import json
from pathlib import Path, PurePosixPath
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
NAME = 'Olist_Delivery_Intelligence_v2'
ZIP = ROOT/'powerbi'/'v2'/f'{NAME}_PBIP.zip'


class PowerBIProjectArchiveTest(unittest.TestCase):
    def test_public_zip_has_no_order_file_and_all_binding_targets(self):
        with zipfile.ZipFile(ZIP) as z:
            self.assertIsNone(z.testzip())
            names = set(z.namelist())
            for n in names:
                self.assertFalse(PurePosixPath(n).is_absolute())
                self.assertNotIn('..', PurePosixPath(n).parts)
                self.assertFalse(n.lower().endswith(('.csv','.pbix','.pbit','.abf')))
            pbip = json.loads(z.read(f'{NAME}.pbip'))
            report = pbip['artifacts'][0]['report']['path']
            link = json.loads(z.read(f'{report}/definition.pbir'))
            sibling = link['datasetReference']['byPath']['path']
            self.assertEqual(sibling, f'../{NAME}.SemanticModel')
            self.assertIn(sibling[3:]+'/definition/relationships.tmdl', names)
            source = z.read(sibling[3:]+'/definition/tables/Fact Orders.tmdl').decode()
            self.assertIn('File.Contents(pOrdersCsvPath)', source)
            self.assertNotIn('Binary.FromText', source)

    def test_six_visible_pages_and_one_route_drillthrough_binding(self):
        def read(z,n): return json.loads(z.read(n))
        with zipfile.ZipFile(ZIP) as z:
            prefix = NAME+'.Report/definition/pages/'
            pages = read(z,prefix+'pages.json')
            ordered = [read(z,prefix+p+'/page.json') for p in pages['pageOrder']]
            self.assertEqual([p['displayName'] for p in ordered if p.get('visibility')!='HiddenInViewMode'],[
                'Executive Overview','Geographic Analysis','Time Analysis','Route Performance','Delay Causes','Insights & Recommendations',
            ])
            hidden = [p for p in ordered if p.get('visibility')=='HiddenInViewMode']
            self.assertEqual(len(hidden),1)
            detail=hidden[0]
            self.assertEqual(detail['pageBinding']['type'],'Drillthrough')
            param=detail['pageBinding']['parameters'][0]
            self.assertEqual(param['boundFilter'],detail['filterConfig']['filters'][0]['name'])
            self.assertEqual(param['fieldExpr'],detail['filterConfig']['filters'][0]['field'])
            self.assertEqual(param['fieldExpr']['Column']['Expression']['SourceRef']['Entity'],'Route')
            self.assertEqual(param['fieldExpr']['Column']['Property'],'Route')
            self.assertEqual(sum(n.endswith('/visual.json') for n in z.namelist()),52)
            cause_page=pages['pageOrder'][4]
            self.assertEqual(read(z,prefix+cause_page+'/page.json')['displayName'],'Delay Causes')
            cause_visuals=[read(z,n) for n in z.namelist()
                           if n.startswith(f'{prefix}{cause_page}/visuals/') and n.endswith('visual.json')]
            self.assertTrue(any(v['visual']['visualType']=='barChart'
                                and 'Series' in v['visual'].get('query',{}).get('queryState',{})
                                for v in cause_visuals))
            fact=z.read(f'{NAME}.SemanticModel/definition/tables/Fact Orders.tmdl').decode()
            for column in ('Carrier Date','Shipping Limit Date','Handoff Delay Days','Delay Cause'):
                self.assertIn(f"column '{column}'",fact)
            for measure in ('Handoff Late Orders','Seller-Attributable Late Rate','Transit-Attributable Late Rate','Seller Share of Late'):
                self.assertIn(f"measure '{measure}'",fact)
            self.assertIn('Columns=13',fact)


if __name__ == '__main__': unittest.main()
