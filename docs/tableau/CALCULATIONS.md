# Tableau calculated fields

[Phase 1 overview](README.md) · [Build guide](BUILD.md) · [Field dictionary](DATA_DICTIONARY.md)

Create each named field in order using **Analysis → Create Calculated Field** on the indicated data source. Copy only the expression. Set Default Properties → Number Format for each percentage to Percentage with two decimal places. Counts use whole numbers with thousands separators. Leave undefined values null and display a dash where supported. Do not use ZN to replace an unavailable rate.

## ReferralSnapshot

| Field name | Expression |
|---|---|
| Referrals | `COUNT([Referral ID])` |
| Pending | `SUM([Pending Flag])` |
| Overdue | `SUM([Overdue Flag])` |
| Due Today | `SUM([Today Flag])` |
| Due Inclusive | `[Overdue] + [Due Today]` |
| Flagged Referrals | `SUM([Quality Flag])` |
| Duplicate Candidates | `SUM([Duplicate Flag])` |
| Pending Rate | `IF [Referrals] > 0 THEN [Pending] / [Referrals] END` |
| Overdue Rate | `IF [Pending] > 0 THEN [Overdue] / [Pending] END` |
| Due Share | `IF [Pending] > 0 THEN [Due Inclusive] / [Pending] END` |
| Quality Rate | `IF [Referrals] > 0 THEN [Flagged Referrals] / [Referrals] END` |
| Documentation Complete | `IF [Referrals] > 0 THEN 1 - SUM([Missing Docs]) / [Referrals] END` |
| Mean Pending Age | `AVG(IF [Pending Flag] = 1 THEN [Age Days] END)` |
| Pending 30 Plus | `SUM(IF [Pending Flag] = 1 AND [Age Days] >= 30 THEN 1 ELSE 0 END)` |
| Pending Missing Docs | `SUM([Pending Flag] * [Missing Docs])` |
| Pending Missing ID | `SUM([Pending Flag] * [Missing ID])` |
| Pooled Overdue Rate | `IF WINDOW_SUM([Pending]) > 0 THEN WINDOW_SUM([Overdue]) / WINDOW_SUM([Pending]) END` |
| Overdue Marker | `IF [Overdue Rate] > [Pooled Overdue Rate] THEN "▲" ELSE "" END` |
| Insight Count | `IF [Pending] > 0 THEN [Due Inclusive] END` |
| Insight Pending | `IF [Pending] > 0 THEN [Pending] END` |
| Insight Text | `IF [Pending] = 0 THEN "No pending referrals in this selection." ELSE "of" END` |
| Insight End | `IF [Pending] > 0 THEN "pending referrals" END` |
| Insight Action | `IF [Pending] > 0 THEN "are due or overdue on" END` |
| Insight Date | `IF [Pending] > 0 THEN MIN([Check Date]) END` |
| Distribution Share | `IF TOTAL([Referrals]) > 0 THEN [Referrals] / TOTAL([Referrals]) END` |

For Distribution Share use **Table (Down)** for Status on Rows and **Table (Across)** for Age Band on Columns. For Pooled Overdue Rate and Overdue Marker use **Specific Dimensions → Clinic** only. Compare unrounded rates. The pooled rate divides the displayed clinics’ total overdue by total pending. A single clinic cannot exceed its own rate. Distribution Share uses the filtered cohort across all displayed bars. Keep Status and Age Band off the shared filters. Do not filter an entire sheet to Pending when it also reports Pending Rate or Documentation Complete. Age is since creation for all statuses unless the formula explicitly tests Pending Flag.

## WorkflowRuns

The first four calculations are **row-level fractions**. Set their default aggregation to Average, then use AVG on every display. Each mark must contain one workflow and one scenario. The next four are aggregate measures that can be used directly if preferred.

| Field name | Expression |
|---|---|
| Run Accuracy | `IF [Batch Size] > 0 THEN [Correct Status] / [Batch Size] END` |
| Run Missed | `IF [True Due] > 0 THEN [Missed Due] / [True Due] END` |
| Run Reconciled | `IF [Batch Size] > 0 THEN [Matched Records] / [Batch Size] END` |
| Run Uninspected | `IF [True Due] > 0 THEN [Uninspected Due] / [True Due] END` |
| Status Accuracy | `AVG([Run Accuracy])` |
| Missed Identification | `AVG([Run Missed])` |
| Reconciliation Accuracy | `AVG([Run Reconciled])` |
| Uninspected Share | `AVG([Run Uninspected])` |
| Selected Scenario | `[Scenario] = [Scenario Choice]` |
| Run Count | `COUNTD([Seed])` |

Create the string parameter **Scenario Choice** before creating Selected Scenario. Use the exact codes in the [scenario key](DATA_DICTIONARY.md#scenario-key). Apply Selected Scenario = True only to the changing comparison table and interval cards. The outage and capacity charts have fixed pairs of scenarios.

### Paired 95% confidence intervals

These are differences in **percentage points** with ReferralDesk minus Enhanced Excel as the direction. 2.04523 is the two-sided 95% Student critical value with 29 degrees of freedom used in the original analysis. Use a single scenario, ReferralDesk only and all 30 distinct seeds. The count guard suppresses partial samples and multiple scenarios. No Seed field on Detail. STDEV uses the sample standard deviation. Format values as ordinary numbers with two decimals, never as percentages after multiplying by 100. Put “pp” after the estimate on the label.

| Field name | Expression |
|---|---|
| Complete Pairs | `COUNTD([Scenario]) = 1 AND COUNTD([Seed]) = 30 AND COUNT([Seed]) = 30 AND COUNT([Status Gap]) = 30` |
| Accuracy pp | `IF [Complete Pairs] THEN 100 * AVG([Status Gap]) END` |
| Accuracy Margin | `IF [Complete Pairs] THEN 100 * 2.04523 * STDEV([Status Gap]) / SQRT(30) END` |
| Accuracy Low | `[Accuracy pp] - [Accuracy Margin]` |
| Accuracy High | `[Accuracy pp] + [Accuracy Margin]` |
| Missed pp | `IF [Complete Pairs] THEN 100 * AVG([Miss Gap]) END` |
| Missed Margin | `IF [Complete Pairs] THEN 100 * 2.04523 * STDEV([Miss Gap]) / SQRT(30) END` |
| Missed Low | `[Missed pp] - [Missed Margin]` |
| Missed High | `[Missed pp] + [Missed Margin]` |
| Reconciliation pp | `IF [Complete Pairs] THEN 100 * AVG([Reconciliation Gap]) END` |
| Reconciliation Margin | `IF [Complete Pairs] THEN 100 * 2.04523 * STDEV([Reconciliation Gap]) / SQRT(30) END` |
| Reconciliation Low | `[Reconciliation pp] - [Reconciliation Margin]` |
| Reconciliation High | `[Reconciliation pp] + [Reconciliation Margin]` |

Intervals describe variation across the specified simulated batches. They do not model uncertainty in human error assumptions or external validity. The [statistical report](../STATISTICAL_ANALYSIS.md) explains pairing, sensitivity and limitations. Reference for authoring is [Tableau aggregate functions](https://help.tableau.com/current/pro/desktop/en-us/calculations_calculatedfields_aggregate_create.htm). Numerical expectations were checked outside Tableau. The Tableau expression parser has not been run.
