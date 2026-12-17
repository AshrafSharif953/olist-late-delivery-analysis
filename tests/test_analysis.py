import unittest
import pandas as pd
from src.analyze import make_cohort, standardize, validated


class CohortTest(unittest.TestCase):
    def test_calendar_boundary_single_origin_and_latest_review(self):
        orders = pd.DataFrame({
            'order_id':['a','b','c'], 'customer_id':['ca','cb','cc'], 'order_status':['delivered']*3,
            'order_purchase_timestamp':['2018-03-01 11:00:00']*3,
            'order_delivered_carrier_date':['2018-03-02 10:00:00','2018-03-03 10:00:00','2018-03-02 10:00:00'],
            'order_delivered_customer_date':['2018-03-08 23:59:59','2018-03-09 00:00:00',None],
            'order_estimated_delivery_date':['2018-03-08 00:00:00']*3,
        })
        customers = pd.DataFrame({'customer_id':['ca','cb','cc'],'customer_state':['SP','SP','SP']})
        items = pd.DataFrame({'order_id':['a','a','b','b','c'],'order_item_id':[1,2,1,2,1],
            'seller_id':['s1','s2','s1','s3','s1'],
            'shipping_limit_date':['2018-03-02 18:00:00']*2+['2018-03-05 18:00:00','2018-03-02 18:00:00','2018-03-02 18:00:00']})
        sellers = pd.DataFrame({'seller_id':['s1','s2','s3'],'seller_state':['SP','SP','RJ']})
        reviews = pd.DataFrame({'review_id':['r1','r2'],'order_id':['a','a'],'review_score':[1,5],
            'review_creation_date':['2018-03-08 00:00:00']*2,
            'review_answer_timestamp':['2018-03-08 16:00:00','2018-03-09 19:00:00']})
        data = dict(orders=orders,customers=customers,order_items=items,sellers=sellers,order_reviews=reviews)
        cohort,audit,_=make_cohort(data)
        self.assertEqual(list(cohort.order_id),['a','b'])
        self.assertEqual(list(cohort.delay_days),[0,1])
        self.assertEqual(list(cohort.geo),['Intrastate','Ambiguous'])
        self.assertEqual(cohort.loc[0,'review_score'],5)
        self.assertEqual(cohort.loc[0,'first_score'],1)
        self.assertEqual(audit.removed.sum(),1)
        # The order with two item deadlines uses the earliest one, so its handoff is one day late.
        self.assertEqual(list(cohort.handoff_days),[0,1])
        self.assertEqual(list(cohort.delay_cause),['On time','Seller handoff only'])

    def test_cause_attribution_separates_handoff_and_transit(self):
        def frame(carrier, delivered):
            return pd.DataFrame({
                'order_id':['a','b','c','d'],'customer_id':['ca']*4,'order_status':['delivered']*4,
                'order_purchase_timestamp':['2018-03-01 11:00:00']*4,
                'order_delivered_carrier_date':carrier,
                'order_delivered_customer_date':delivered,
                'order_estimated_delivery_date':['2018-03-08 00:00:00']*4})
        orders=frame(['2018-03-02 10:00:00','2018-03-03 10:00:00','2018-03-02 10:00:00','2018-03-04 10:00:00'],
                     ['2018-03-08 10:00:00','2018-03-09 10:00:00','2018-03-10 10:00:00','2018-03-12 10:00:00'])
        customers=pd.DataFrame({'customer_id':['ca'],'customer_state':['SP']})
        items=pd.DataFrame({'order_id':['a','b','c','d'],'order_item_id':[1]*4,'seller_id':['s1']*4,
                            'shipping_limit_date':['2018-03-02 18:00:00']*4})
        sellers=pd.DataFrame({'seller_id':['s1'],'seller_state':['SP']})
        reviews=pd.DataFrame({'review_id':[],'order_id':[],'review_score':[],'review_creation_date':[],'review_answer_timestamp':[]})
        cohort,_,extra=make_cohort(dict(orders=orders,customers=customers,order_items=items,sellers=sellers,order_reviews=reviews))
        # d: late handoff by two days and transit of eight days exceeds the six-day window.
        self.assertEqual(list(cohort.delay_cause),['On time','Seller handoff only','Transit only','Both'])
        self.assertEqual(list(cohort.handoff_days),[0,1,0,2])
        self.assertEqual(extra['delay_cause_counts'],{'On time':1,'Seller handoff only':1,'Transit only':1,'Both':1})

    def test_validate_rejects_duplicate_key(self):
        with self.assertRaisesRegex(ValueError,'Duplicate key'):
            validated(pd.DataFrame({'id':['x','x']}),['id'])

    def test_standardization_discards_unsupported_strata_and_uses_common_weights(self):
        df = pd.DataFrame({'days':[1]*4 + [2]*6 + [3],
            'late':[False,False,True,True]+[False,False,True,True,True,True]+[False],
            'bad':[0,0,1,1]+[1,0,0,1,0,1]+[0]})
        result = standardize(df,['days'],min_arm=2)
        self.assertEqual(result['retained'],10)
        self.assertEqual(result['cells'],2)
        self.assertAlmostEqual(result['on_time_rate'],.3)
        self.assertAlmostEqual(result['late_rate'],.7)
        self.assertAlmostEqual(result['gap_pp'],40)


if __name__=='__main__':
    unittest.main()
