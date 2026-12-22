<!-- Generated from templates/ by src/render_docs.py. Edit the template, not this file. -->
# Memo: where our seller-acquisition budget really pays off

**To:** Head of Marketing, Head of Sales
**From:** Marketing Analytics
**Re:** Channel performance measured on seller revenue, not lead volume. Recommendation for next quarter.
*Portfolio case study written as if for Olist's leadership, using Olist's public data; not affiliated with Olist.*

**Data:** 5,998 MQLs first contacted Jan–May 2018, their 781 closed deals, and those sellers' orders to 31 Aug 2018.

---

### Situation
We currently judge acquisition channels on lead volume and cost per lead. Olist doesn't earn anything from a lead, though. It earns a commission when a new seller **sells**. I followed every lead through to closed deal, first sale and 90-day GMV to see which channels produce sellers who generate sales.

### Three findings
1. **Lead volume and lead value point in different directions.** Social is 17.5% of our MQLs but produces 5.8% of expected 90-day seller GMV. A paid-search lead is worth **R$67.71** of 90-day GMV against **R$14.96** for a social lead (4.5×). Social (6.3%) and email (4.0%) convert at under half the 13.0% average.
2. **Half of the sellers we close never sell.** 51.4% of sellers won before the data ends (380 of 740) never made a sale. Only 43.7% sell within 90 days. Paid-search sellers do best (55.2%), and activation by sales rep ranges from 29.2% to 60.0%.
3. **Value is concentrated.** The top 10% of new sellers generate 80.1% of their GMV. "Online big" businesses average R$1,632 in their first 90 days, offline businesses R$92. What kind of business a lead is matters as much as where it came from.

### Recommendation
1. **Change the scorecard.** Report **revenue per MQL (90d)** and **cost per activated seller** next to CPL in every channel review.
2. **Test a budget shift:** move 20% or more of social spend to paid search in a controlled 6–8 week test (design below). Hold off on a full reallocation until the test reads out.
3. **Add an activation target** shared by sales and seller onboarding: first sale within 90 days of closing.
4. **Fix tracking.** 14.3% of MQLs have no recorded channel. Enforce UTM parameters and form-level source capture.
5. **Fix social before cutting it.** Its main landing page (LP-003, 495 MQLs) converts at 5.5%. Re-target social to online businesses and test a new page.

### Expected impact (ASSUMED costs, illustrative)
We have no spend data in this dataset, so costs per lead are assumptions (paid search R$100, social R$60) that Finance should replace with actuals. On those assumptions, moving 20% of social budget (R$7,567 per quarter) to paid search adds about **R$3,237 of 90-day GMV per quarter** (95% range R$900 to R$5,553) and about 2.6 more activated sellers.
**The direction doesn't depend on the exact costs:** paid search beats social on GMV per R$ unless its cost per lead is more than 4.5× social's.

### Risks
- **Diminishing returns:** extra paid-search leads may be worse than today's. If they're only half as valuable, the gain falls to R$675 and could be zero. That's why we test first.
- **Correlation, not causation:** channels attract different businesses, so the test, not this analysis, proves cause.
- **Small numbers:** the funnel is small, so a modest shift will move only a few sellers per quarter. The test must be big enough to read (below).
- **Single-touch attribution** undervalues channels that assist rather than close, such as social for awareness.

### Next steps: 6–8 week test
| Item | Design |
|---|---|
| **Test** | Geo split: randomly assign Brazilian states (stratified by past MQL volume) to *test* (social budget cut, the same R$ moved to paid search) or *control* (no change). Spend in test regions is shifted by a large share (e.g. half of social) so the difference is detectable. |
| **Primary metric** | Activated sellers (first sale within 30 days of closing) per R$1,000 of combined social + paid-search spend. |
| **Secondary** | MQLs, MQL→won conversion (readable at ~60 days, since 70.6% of deals close within 30 days), revenue per MQL at 90 days. |
| **Guardrails** | Total MQL volume, sales-rep workload, CPL. Stop early if paid-search CPL rises above the 4.5× break-even. |
| **Decision rule** | Roll out if test regions show more activated sellers per R$ than control with a 95% bootstrap interval above zero. Otherwise keep the budget and focus on activation. |
| **Owners** | Marketing (budget, tracking), Sales (activation SLA), Analytics (randomisation, readout). |
