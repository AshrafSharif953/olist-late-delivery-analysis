# Cost scenarios | a framing tool, not an estimate

**Nothing in this file is an estimate of what Olist lost, and no input in it comes from Olist.** It is a worksheet for one question a reader may bring: which numbers would a company need in order to say what late orders cost it, and which of those numbers does it already hold? Read it as a checklist of missing data, not as a price.

## Why it exists

The public dataset has no refunds, no customer contact costs and no repeat-purchase history. What late orders cost cannot be answered from this source at all. Publishing a single number would hide that. So the model is published as declared inputs instead: the value used, the reason for that value, and the system that would supply the real one. The point is that a reader can see the shape of the calculation and then fill it with their own figures, or notice that they cannot.

## The arithmetic

```
exposure = late orders × share contacted      × contact cost per order
         + late orders × make-good share      × make-good cost per case
         + late orders × churn share          × lost contribution per customer
```

Three terms, applied to four observed late populations (all late orders, seller-attributable, transit-attributable, São Paulo → Rio de Janeiro) under a low, mid and high case. The model code is `cost_scenarios` in `src/analyze.py`; the outputs are `output/cost_assumptions.csv` and `output/cost_sensitivity.csv`.

## The six assumptions

| Assumption | Value used (low / mid / high) | Why this number | What real data would replace it |
|---|---|---|---|
| Proactive contact cost per late order | R$0.75 / 1.50 / 3.00 | One transactional message per contacted order. The low end is an email-only send, the high end is an SMS plus a few minutes of an agent handling the reply. A guess at Brazilian bulk messaging rates, not a quote. | The messaging provider invoice divided by sends, plus average agent minutes per contacted order from the helpdesk ticket log. |
| Share of late orders contacted | 50% / 75% / 100% | Not every late order has a reachable customer or triggers the flow. 100% is the arithmetic ceiling, included so the top of the range is bounded by something rather than by another guess. | Share of late orders that actually received a proactive message, read straight from the CRM or helpdesk if such a flow exists. This is the cheapest input to replace. |
| Share needing a resend or partial refund | 1% / 3% / 6% | Low single digits, because most late orders are days late, not lost. The widest guess in the model: the source has no refund or return field at all. | Refund, return and replacement records joined to late orders, as a share of late orders with a partial or full refund or a resend. |
| Resend or make-good cost per case | R$25 / 35 / 45 | A second shipment or a voucher for a typical low-value e-commerce basket, plus handling. Not the item price, which the source does not carry. | Average cost of a replacement shipment and the average refund amount on late orders, from finance or the returns system. |
| Incremental churn among late customers | 2% / 5% / 9% | The extra customers who do not come back because of the delay. 2% is near noise, 9% is a badly handled experience. The source has no repeat-order field, so the range is judgement. | Repeat-purchase rate of late versus on-time customers over a fixed horizon, such as 90 or 180 days, from the company's own order history. |
| Lost contribution per churned customer | R$40 / 60 / 80 | Future margin on one or two more orders of a typical basket. Margin, not revenue, so it is not comparable to a basket value. | Average contribution margin per customer over the same horizon, from the margin report. |

## Which assumption decides the answer

At the mid case the churn term is 58% of the total (R$19,620 of R$33,827), contact is 22% and make-good 20%. A company that knows only its contact and refund costs still does not have the answer: the number that moves the result is repeat purchase after a late delivery. That is also the hardest one to measure, which is the honest reason this stays a worksheet.

Replace in this order:

1. Share contacted and contact cost. Cheapest, from the helpdesk and the messaging bill.
2. Make-good share and cost, from refunds and replacement shipments.
3. Churn and lost contribution, from repeat-purchase and margin history over a fixed horizon.

## What the model reports

| Population | Late orders | Low | Mid | High | Mid per late order |
|---|---:|---:|---:|---:|---:|
| All late orders | 6,531 | R$9,314.50 | R$33,827.00 | R$84,273.00 | R$5.18 |
| Seller-attributable late orders | 1,457 | R$2,081.00 | R$7,559.50 | R$18,766.00 | R$5.19 |
| Transit-attributable late orders | 5,708 | R$8,125.50 | R$29,506.50 | R$73,634.00 | R$5.17 |
| São Paulo → Rio de Janeiro late orders | 1,152 | R$1,652.00 | R$6,001.00 | R$14,881.00 | R$5.21 |

Across all late orders that is R$1.43 to R$12.90 per late order, mid case R$5.18. Per-late-order figures move little between populations because the same six inputs are applied to each; the totals differ only with the count of late orders.

It reports exposure under stated assumptions. It does not estimate savings, avoided cost, return on investment, or the effect of any intervention. The mid case is not a forecast. A cost per late order is not a cost per prevented late order: prevention would also remove the orders that were late and handled well, which this model never prices.

## Scope

Amounts are in Brazilian reais for a Brazilian marketplace. A reader in another market should replace the currency and the rates before reading anything into the totals. The inputs are illustrative in the same way the seller state is an origin proxy: both are the best available stand-in, and both are labelled as one.
