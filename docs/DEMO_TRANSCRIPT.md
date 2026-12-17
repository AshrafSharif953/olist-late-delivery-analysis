# Olist delivery reliability | Demo transcript

English AI-generated narration. It is not Ashraf Sherif's voice.

## The question

What happens when you ask a customer to rate a delivery before it arrives? This independent portfolio project starts with that question. It uses real, anonymized orders from Olist, a Brazilian e-commerce marketplace. We look at purchases from January twenty seventeen through August twenty eighteen. The goal is twofold: find the delivery routes worth investigating, and check whether review timing changes the story about late orders.

## The data

Five source files came into Python: orders, customers, items, sellers, and reviews. The pipeline checks keys and joins before producing one row per order, then reconciles the headline counts in SQLite. The final delivered cohort contains ninety-six thousand, two hundred and three orders. Six point eight percent arrived after the estimated calendar date. An order that arrived on its estimated day still counts as on time.

## Filter the dashboard

To use the dashboard, choose a purchase period and use the origin and destination selectors to narrow the route. The headline numbers and monthly chart update together. The route table shows both count and rate, because the biggest route isn't always the biggest problem. São Paulo to Rio de Janeiro carried eight point five percent of assigned orders, but seventeen point six percent of their late deliveries. That's the first route I'd examine, using recent handoff and carrier data.

## Review timing

The review comparison uses the same mix of delivery speeds and purchase quarters. With all answer timings included, the low-rating gap was twenty-two point nine percentage points. Restricting to answers at or after recorded delivery, it was two point eight. That doesn't mean late delivery has little effect. The group of customers answering changes. Keep pre-delivery feedback separate from post-delivery ratings when comparing service quality.

## Reproduce the project

Start with the executive summary, then open the dashboard to explore. The repository has the charts, report, SQL notes, and instructions to rebuild the results from the original public files. It also has a Power B I Desktop guide if you want to make a Windows version yourself. This is a historical case study, not a claim about Olist today. The important lesson is simple: look at when the feedback was collected before you decide what a rating means.
