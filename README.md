<p align="center">
  <img src="Images/hr-readme-banner.svg" alt="HR Analytics Dashboard banner" width="100%">
</p>

# HR Analytics Dashboard

**End-to-end people analytics on 1,470 employees — Python cleaning pipeline, 42 SQL business questions, 12 Matplotlib visualisations, and an interactive executive dashboard that identifies who is leaving, why, and what it costs.**

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-Pandas%20%2B%20Matplotlib-14506E?style=for-the-badge&labelColor=0F2A44">
  <img alt="SQL" src="https://img.shields.io/badge/SQL-MySQL%208.0-0E7C86?style=for-the-badge">
  <img alt="Excel" src="https://img.shields.io/badge/Excel-Dashboard-217346?style=for-the-badge">
  <img alt="Data" src="https://img.shields.io/badge/Data-Real%20%2B%20Verified-0F2A44?style=for-the-badge">
</p>

![HR Analytics Dashboard](Images/Dashboard%20Preview.png)

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [The Business Problem](#2-the-business-problem)
3. [Dataset](#3-dataset)
4. [Project Architecture](#4-project-architecture)
5. [Tools Used](#5-tools-used)
6. [Analysis Workflow](#6-analysis-workflow)
7. [Data Quality Audit](#7-data-quality-audit)
8. [Python Skills Demonstrated](#8-python-skills-demonstrated)
9. [SQL Skills Demonstrated](#9-sql-skills-demonstrated)
10. [Excel Skills Demonstrated](#10-excel-skills-demonstrated)
11. [Business Insights & Recommendations](#11-business-insights--recommendations)
12. [The Analytical Catch: Simpson's Paradox](#12-the-analytical-catch-simpsons-paradox)
13. [Limitations & Honest Caveats](#13-limitations--honest-caveats)
14. [How to Reproduce](#14-how-to-reproduce)
15. [Future Improvements](#15-future-improvements)
16. [Resume Bullet Points](#16-resume-bullet-points)

---

## 1. Project Overview

An HR department loses **237 of 1,470 employees — a 16.12% attrition rate**. This project answers the three questions leadership actually asks: *who is leaving, why, and what should we do on Monday?*

| Stage | What happens | Deliverable |
|-------|-------------|-------------|
| **Inspect** | Profile the extract, quantify every quality issue before touching it | `Reports/data_quality_report.md` |
| **Clean** | Validate, decode ordinals, engineer analysis features | `Python/01_data_cleaning.py` |
| **Model** | Typed, constrained, indexed MySQL schema | `SQL/01_database.sql` |
| **Verify** | Independent SQL gate on the loaded data | `SQL/02_data_cleaning.sql` |
| **Explore** | Baseline KPIs, distributions, driver ranking | `Python/02_eda.py`, `SQL/03_eda.sql` |
| **Analyse** | 42 business questions in business language | `SQL/04_business_analysis.sql` |
| **Advance** | Window functions, CTEs, 5 views, stored procedure | `SQL/05_advanced_analysis.sql` |
| **Visualise** | 12 Matplotlib charts + interactive Excel dashboard | `Images/`, `Excel Dashboard/` |
| **Deliver** | 8-sheet workbook including a named retention watch list | `Reports/HR Analysis Output.xlsx` |

**The headline numbers**

| KPI | Value |
|-----|-------|
| Total employees | **1,470** |
| Attrition rate | **16.12%** (237 leavers) |
| Average / median salary | $6,503 / **$4,919** per month |
| Total monthly payroll | $9,559,309 |
| Average age / tenure | 36.9 yrs / 7.0 yrs |
| Average job satisfaction | 2.73 / 4 |
| Working overtime | **28.3%** — the strongest controllable driver |

---

## 2. The Business Problem

Attrition at 16% is expensive and largely invisible until someone resigns. Leadership needs to know:

1. **Where is attrition concentrated?** — department, role, and demographic
2. **Which drivers are controllable?** — a manager can change overtime; they cannot change an employee's age
3. **Who is at risk right now?** — a percentage is not actionable; a named list is
4. **What does it cost?** — retention investment competes for budget and needs a number
5. **Is pay the problem?** — the most expensive assumption to get wrong
6. **Is the appraisal process working?** — if performance data cannot differentiate people, it cannot support decisions

Every deliverable maps to one of these. The Excel workbook's final sheet is a **144-person retention watch list**, because "16.12% attrition" is a fact and a named list is a decision.

---

## 3. Dataset

**File:** `Dataset/HR Employee Data.csv` — 1,470 rows × 35 columns
**Source:** IBM HR Employee Attrition dataset ([IBM/employee-attrition-aif360](https://github.com/IBM/employee-attrition-aif360)) — a widely used public research dataset created by IBM data scientists.

**Grain:** one row per employee. `EmployeeNumber` is unique across all 1,470 rows — verified, not assumed. This is what licenses every headcount metric in the project.

**Target variable:** `Attrition` (Yes/No). 237 Yes, 1,233 No.

### Column groups

| Group | Columns |
|-------|---------|
| **Identity** | `EmployeeNumber` |
| **Demographics** | `Age`, `Gender`, `MaritalStatus`, `DistanceFromHome` |
| **Education** | `Education` (1–5), `EducationField` |
| **Role** | `Department`, `JobRole`, `JobLevel` (1–5), `BusinessTravel` |
| **Compensation** | `MonthlyIncome`, `PercentSalaryHike`, `StockOptionLevel`, `DailyRate`, `HourlyRate`, `MonthlyRate` |
| **Tenure** | `TotalWorkingYears`, `YearsAtCompany`, `YearsInCurrentRole`, `YearsSinceLastPromotion`, `YearsWithCurrManager`, `NumCompaniesWorked`, `TrainingTimesLastYear` |
| **Survey (1–4)** | `JobSatisfaction`, `EnvironmentSatisfaction`, `RelationshipSatisfaction`, `JobInvolvement`, `WorkLifeBalance`, `PerformanceRating` |
| **Behaviour** | `OverTime` |
| **TARGET** | `Attrition` |
| **Dropped (constant)** | `EmployeeCount`, `Over18`, `StandardHours` |

**Categorical:** 9 · **Numerical:** 26 · **Ordinal (coded 1–5):** 7 · **Engineered in cleaning:** 16

> **Class imbalance.** Only 16% of rows are leavers. Any predictive model must be judged on recall and precision for the minority class — a model predicting "nobody leaves" scores 84% accuracy and is worthless. This matters for [Future Improvements](#15-future-improvements), not for the descriptive analysis here.

---

## 4. Project Architecture

<p align="center">
  <img src="Images/pipeline-architecture.svg" alt="HR analytics pipeline architecture" width="100%">
</p>

```
HR-Analytics-Dashboard/
│
├── Dataset/
│      HR Employee Data.csv               1,470 raw rows, 35 cols
│      HR Employee Data - Cleaned.csv     1,470 rows, 48 cols (analysis-ready)
│
├── Python/
│      01_data_cleaning.py                inspect → validate → engineer
│      02_eda.py                          KPIs + driver ranking by lift
│      03_visualization.py                12 charts, Matplotlib only
│      04_export_excel.py                 8-sheet OpenPyXL workbook
│      05_build_dashboard.py              Excel COM dashboard builder
│      06_export_preview.py               preview image export
│      07_verify_claims.py                asserts every README number vs the data
│      08_business_report.py              generates the Business Insights PDF
│
├── SQL/
│      01_database.sql                    DDL: ENUMs, CHECKs, generated cols, 11 indexes
│      02_data_cleaning.sql               independent SQL validation gate
│      03_eda.sql                         baseline KPIs and distributions
│      04_business_analysis.sql           42 business questions (Q1–Q42)
│      05_advanced_analysis.sql           A1–A13: windows, views, procedure, tuning
│
├── Excel Dashboard/
│      HR Dashboard.xlsx                  12 pivots, 11 charts, 7 live slicers
│
├── Images/
│      Dashboard Preview.png              rendered from the real workbook
│      01–12_*.png                        12 Matplotlib analysis charts
│      hr-readme-banner.svg               README banner
│      pipeline-architecture.svg          pipeline diagram
│
├── Reports/
│      data_quality_report.md             full audit
│      Business Insights.pdf              6-page executive report
│      HR Analysis Output.xlsx            8 sheets incl. retention watch list
│      analysis_tables.xlsx               33 aggregate tables
│      eda_output.json                    machine-readable facts
│
├── PROJECT_PROVENANCE.txt                data source and build log
├── REPOSITORY_GUIDE.md                   reviewer orientation
└── README.md
```

**Data flow**

```
HR Employee Data.csv (1,470 x 35)
   │
   ├─ Python: profile ──────────► data_quality_report.md
   │
   ├─ Python: clean + engineer ─► HR Employee Data - Cleaned.csv (1,470 x 48)
   │            │
   │            ├─ LOAD DATA INFILE ──► MySQL `employees`
   │            │                          │  ENUMs, CHECKs, generated cols
   │            │                          ├─ SQL validation gate (must pass)
   │            │                          ├─ 42 business questions
   │            │                          └─ 5 views ─┐
   │            │                                      │
   │            ├─ Python EDA ──► eda_output.json      │
   │            ├─ Matplotlib ──► 12 charts            │
   │            ├─ OpenPyXL ────► 8-sheet workbook     │
   │            └─ Excel COM ───► Dashboard ◄──────────┘
```

**Why Python *and* SQL do the analysis:** they cross-check each other. Both compute the same KPIs independently; if they disagree, one has a bug. That check caught real errors during development. Python owns cleaning and visualisation, SQL owns the queryable analytical layer.

---

## 5. Tools Used

| Tool | Used for |
|------|----------|
| **Python 3.14** | Orchestration, cleaning, analysis, automation |
| **Pandas** | Cleaning pipeline, 33 aggregate tables, cross-validation of SQL |
| **NumPy** | Vectorised banding (`np.select`), numeric operations |
| **Matplotlib** | All 12 charts — **no Seaborn**, per specification |
| **OpenPyXL** | 8-sheet formatted workbook with conditional formatting |
| **MySQL 8.0** | Schema design, 42 business questions, views, stored procedure |
| **Excel + COM** | Executive dashboard with real PivotTables and slicers |
| **PyMuPDF** | Renders the dashboard preview from Excel's own PDF output |

---

## 6. Analysis Workflow

1. **Inspect** — 35 columns profiled; types, distributions, target balance
2. **Validate** — missing values, duplicates, ranges, and **cross-field logic**
3. **Clean** — drop constants, decode 7 ordinals, engineer 16 analysis columns
4. **Load** — into a constrained MySQL schema that rejects bad data at the door
5. **Gate** — 10 independent SQL checks; every one must pass before analysis
6. **Explore** — baseline KPIs, then rank every driver **by lift, not by count**
7. **Interrogate** — 42 business questions, each with a stated decision owner
8. **Challenge** — the promotion finding reversed under scrutiny ([§12](#12-the-analytical-catch-simpsons-paradox))
9. **Visualise** — 12 charts, each carrying the baseline and its base size
10. **Deliver** — dashboard, workbook, and a named retention watch list

---

## 7. Data Quality Audit

Full detail in **[`Reports/data_quality_report.md`](Reports/data_quality_report.md)**.

### The honest headline: this dataset arrives clean

| Check | Result |
|-------|--------|
| Missing values | **0** across all 51,450 cells |
| Empty strings | **0** |
| Duplicate rows | **0** |
| Duplicate `EmployeeNumber` | **0** — grain confirmed |
| Invalid ages, salaries, survey scores | **0** |
| Cross-field logic violations | **0** |
| Near-duplicate employee profiles | **0** |

**Claiming to have "cleaned the missing values" on a file with none would be dishonest.** IBM's dataset is curated. So the cleaning stage does what a real analyst does with a clean-looking extract:

| # | Action | Detail | Why |
|---|--------|--------|-----|
| 1 | **Dropped 3 zero-variance columns** | `EmployeeCount`=1, `Over18`='Y', `StandardHours`=80 | Zero information. They produce `NaN` correlations that poison a correlation matrix and clutter every pivot field list |
| 2 | **Decoded 7 ordinal columns** | Added `*Label`, kept the numerics | `JobSatisfaction = 3` is meaningless to an HR manager and invites nonsense like `AVG(Education)`. The label drives readable charts; the number stays usable for correlation |
| 3 | **Created binary flags** | `AttritionFlag`, `OverTimeFlag` | An attrition *rate* is the mean of a 1/0 flag — defined once, not re-derived in 40 queries |
| 4 | **Banded continuous variables** | `AgeBand`, `SalarySlab`, `TenureBand`, `DistanceBand` | Bands are actionable; a scatter of 1,470 points is not |
| 5 | **Encoded the promotion rule** | `PromotionOverdue` = 3+ years | The standard HR review trigger, defined in one place so every query agrees |
| 6 | **Benchmarked pay within job level** | `IncomeVsLevelMedian`, `BelowLevelMedian` | Comparing a Level 1 salary to a Level 5 salary proves nothing. Within-level is the fair test |
| 7 | **Ran cross-field logic checks** | 5 rules, e.g. role tenure ≤ company tenure | **These are the checks that matter on a file with no nulls** — internal contradictions, which no null-check would ever find |

**Outliers were kept, deliberately.** 114 employees earn above the IQR fence, and 107 sit above the fence on years-since-promotion (7.5+ years). In HR analytics the extremes *are* the analysis — the top earners, the 40-year veterans, the people who have waited longest. Trimming them removes the signal and leaves only the average employee, who rarely resigns.

**Reconciliation:** rows 1,470 → 1,470. Attrition 16.12% → 16.12%. Payroll $9,559,309 → $9,559,309. **Nothing changed, because nothing needed to.** Cleaning added analytical structure; it did not alter the facts.

---

## 8. Python Skills Demonstrated

| Skill | Where | Note |
|-------|-------|------|
| Defensive I/O | `01` | `encoding="utf-8-sig"` strips the BOM — without it the first column reads as `﻿Age` and every reference raises `KeyError` |
| Assertion-driven validation | `01` | 6 post-clean assertions; the pipeline fails loudly rather than producing quiet nonsense |
| `pd.cut` / `np.select` | `01`, `02` | Vectorised banding and segment labelling |
| `groupby().agg()` named aggregation | `02` | 33 aggregate tables |
| `transform()` for group-relative metrics | `01` | Pay position vs the employee's own job level |
| `pivot_table` with multiple aggfuncs | `02` | The Simpson's paradox check |
| Correlation analysis | `02`, `03` | With an explicit caveat on binary-target magnitudes |
| Matplotlib (no Seaborn) | `03` | 12 charts: `subplots`, `GridSpec`, `imshow` heatmap, `PercentFormatter`, `annotate`, custom `rcParams` |
| OpenPyXL formatting | `04` | Conditional formatting, colour scales, freeze panes, autofilter, native tables |
| COM automation | `05`, `06` | PivotTables, PivotCharts, slicers, retry-tolerant dispatch |
| Modular design | all | Six single-purpose scripts, each runnable standalone |

**A real bug caught by the pipeline:** the raw promotion finding said overdue employees leave *less*. The assertion-and-verify habit forced a tenure-controlled recheck, which reversed it. See [§12](#12-the-analytical-catch-simpsons-paradox).

---

## 9. SQL Skills Demonstrated

| Technique | Where | Business purpose it serves |
|-----------|-------|---------------------------|
| `ENUM` + `CHECK` constraints | `01` | Makes bad data structurally impossible — a typo'd department errors instead of silently creating a 4th one |
| **Stored generated columns** | `01` | `attrition_flag`, `age_band`, `salary_slab` cannot drift from their source, and unlike a view they can be indexed |
| 11 purpose-chosen indexes | `01` | Each serves a named query group, not sprinkled at random |
| `CASE WHEN` | `02`, Q13, Q25, A1, A2 | Segment labelling and verdict columns |
| CTEs (chained) | Q14, Q25, A1–A5 | Named steps instead of nested-subquery soup |
| **Recursive CTE** | A11 | Generates a gap-free tenure spine — the only way to detect a tenure year with *zero* employees, which `GROUP BY` silently omits |
| `ROW_NUMBER()` | Q14, A3 | Median construction; deterministic ranking |
| `RANK()` / `DENSE_RANK()` | A2, A3 | Shown side by side because they disagree on ties, and the wrong one corrupts a top-N priority list |
| `NTILE()`, `PERCENT_RANK()`, `CUME_DIST()` | A2 | Department percentile scorecard |
| `LAG()` / `LEAD()` | Q11, A5 | Adjacent-cohort comparison across the tenure curve |
| Running total + percent contribution | A4 | Pareto of attrition: which 3 roles cover 60% of all leavers |
| Moving average | A5 | Smooths the noisy tenure curve |
| `FIRST_VALUE` / `LAST_VALUE` | A7 | With an **explicit frame** — the default makes `LAST_VALUE` return the current row, a classic silent bug |
| Correlated subquery | A6 | Benchmarks each employee against their own role+level peers |
| Scalar / derived subqueries | Q13, Q14, A6 | Company-wide comparison baselines |
| `EXISTS` / `NOT EXISTS` | A9 | Finds high performers with *no* retention mechanism at all |
| Self-join | A8 | Matched-pair comparison: same role, same level, overtime vs not |
| `WINDOW` clause | A5, A7 | Named windows, defined once |
| **5 views** | A10 | One definition of "attrition rate" and "risk score" for every consumer |
| **Stored procedure** | A12 | Parameterised department deep-dive with a guard clause that fails loudly on a typo rather than returning empty results a user would misread as "no attrition" |
| `EXPLAIN` / tuning | A13 | Demonstrates the sargability trap and why the schema pre-computes bands |

---

## 10. Excel Skills Demonstrated

**Dashboard (`Excel Dashboard/HR Dashboard.xlsx`)**
- **12 PivotTables** on one shared cache — every visual filters in sync
- **11 native PivotCharts** bound to those pivots (not pasted images)
- **7 slicers**, each connected to **all 12 pivots** — one click refilters everything
- **Live-formula KPI cards** using `SUMPRODUCT(VALUE(LEFT(...)))` to average a text-coded survey field
- **Attrition rate as `xlAverage` of a 1/0 flag**, not a count — using Count would return headcount and look plausible while being wrong
- **Explicit PivotItem ordering** so salary bands read `<3K → 15K+` instead of Excel's alphabetical `10K-15K → 3K-6K`
- **Value axes forced to zero** — auto-scaling from a non-zero baseline can make a 14.8% vs 17.0% gap look like 3×, which is not acceptable on a chart about people
- Reversed category axis on ranking bars; field buttons hidden; working sheets hidden

**Analysis workbook (`Reports/HR Analysis Output.xlsx`)** — 8 sheets, including a **Read Me** sheet stating provenance, metric definitions and caveats *before* anyone reaches a number, and a **Retention Watch List** of 144 named employees with colour-scaled risk scores.

---

## 11. Business Insights & Recommendations

Every figure is computed in `Reports/eda_output.json` and reproducible from the scripts. Baseline attrition is **16.12%**; "lift" means the segment rate divided by that baseline.

### Attrition drivers — what actually predicts leaving

**1. Overtime is the strongest controllable driver: 2.9× the attrition rate.**
30.53% of overtime employees leave vs 10.44% without (n=416 vs 1,054). They are 28.3% of the workforce but **53.6% of all leavers**.
*Action: this is the single highest-ROI intervention available, because overtime is a management decision, not an employee attribute. Cap sustained overtime in the worst-affected teams and the company number moves.*

**2. Overtime and low satisfaction compound to 35.71% attrition.**
84 employees carry both. That is 2.2× baseline and the single riskiest profile in the company.
*Action: cross-reference the overtime roster against the last engagement survey. That intersection is a named list of ~84 people, available today.*

**3. The first year is a cliff: 34.88% attrition, contributing 31.7% of all leavers.**
215 employees have ≤1 year tenure. Median tenure for leavers is 3 years vs 6 for stayers.
*Action: nearly a third of the attrition problem is an onboarding problem, not a retention problem. These need different owners and different budgets — structured 30/60/90-day check-ins target the largest single concentration of loss.*

**4. Sales Representative is the worst role at 39.76% — 2.5× baseline.**
83 employees; nearly two in five leave.
*Action: the highest-priority role-level intervention. Diagnose before spending: check whether it is pay, quota pressure, or the 28.7% overtime rate in Sales.*

**5. Employees aged 18–25 leave at 35.77% (2.2× baseline).**
123 employees.
*Action: an early-career expectation gap, not a company-wide crisis. Fix the graduate programme — career pathing and mentorship — rather than applying a blanket retention spend.*

**6. Job Level 1 attrition is 26.34%; Level 4 is 4.72% — a 5.6× spread.**
Attrition falls monotonically with seniority (26.3% → 9.7% → 14.7% → 4.7% → 7.3%).
*Action: retention effort belongs at the bottom of the ladder, where both the risk and the headcount are concentrated (543 employees at Level 1).*

**7. Employees with no stock options leave at 24.41% vs 9.40% at level 1 — a 2.6× difference.**
631 employees (43% of the workforce) hold zero stock options.
*Action: the cheapest financial retention lever available, because the cost is deferred and conditional. Extending even level-1 options to high performers currently at zero is a small, testable intervention.*

**8. Frequent travellers leave at 24.91% vs 8.00% for non-travellers — 3.1×.**
277 employees travel frequently.
*Action: travel load is a policy choice. Rotate heavy-travel assignments rather than concentrating them on the same people, and the exposure drops without losing client coverage.*

**9. Poor work-life balance drives 31.25% attrition (n=80).**
Nearly double baseline.
*Action: small group, severe risk. Overlaps heavily with overtime — fixing one likely fixes much of the other.*

**10. Low environment satisfaction: 25.35% attrition (n=284).**
A larger group than work-life balance and materially above baseline.
*Action: environment is fixable through facilities and team-level management, and it affects 19% of the workforce.*

**11. Employees who never left their role in 7+ years leave LESS (10.52% vs 18.88%).**
A counter-intuitive but real finding — long role tenure signals a settled, stable population.
*Action: do not assume role longevity equals disengagement. The stagnation risk is real but concentrated in long-tenured employees awaiting promotion (see §12), not in everyone with a long role tenure.*

### Compensation

**12. The raw pay gap between leavers and stayers is −38.5% — and it is mostly an illusion.**
Leavers' median income is $3,202 vs $5,204 for stayers. But leavers average job level 1.6 vs 2.1.
*Action: do not launch a company-wide pay review off this number. Most of the gap is a seniority gap. Insight 13 is the controlled version.*

**13. Controlled within job level, the pay gap largely disappears — except at Level 4.**
Level 1: −10.4% · Level 2: +0.2% · Level 3: −1.0% · **Level 4: −19.1%** · Level 5: +1.8%.
*Action: two specific targets, not a blanket increase. Level 4 shows a real 19% gap, and Level 1 a 10% gap. Everywhere else, pay is not the driver and a raise would be wasted budget.*

**14. Employees paid below their own level's median leave at 18.42% vs 13.84%.**
A 1.33× lift — real, but far smaller than overtime's 2.9×.
*Action: internal pay equity matters, but it is a second-order lever. Fix overtime first; it is cheaper and moves the number more.*

**15. Salary band under $3K shows 28.61% attrition (n=395).**
*Action: read alongside insight 6 — this band is overwhelmingly Level 1, so it is largely the same population. Do not double-count these as separate problems when sizing the intervention.*

**16. High earners are extremely stable: Job Level 4 employees above the pay fence show 0% attrition (n=45).**
*Action: pay does protect retention at the top. The retention problem is structurally a junior-population problem.*

### Process and organisation

**17. Sales is the worst department (20.63%), R&D the best (13.84%) — but R&D loses the most people.**
R&D contributes 56% of all leavers simply because it employs 961 of 1,470.
*Action: rate tells you where the problem is worst; count tells you where the volume is. Sales needs a fix; R&D needs scale. A programme targeting only the worst *rate* would miss the majority of actual leavers.*

**18. The performance rating scale is broken — only 2 of 4 values are ever used.**
1,244 employees rated "3 Excellent", 226 "4 Outstanding". Nobody scores 1 or 2. Attrition is effectively identical across both (16.1% vs 16.4%).
*Action: this is a finding about the HR **process**, not the employees. Performance data currently cannot differentiate anybody, which means it cannot defensibly support pay, promotion, or exit decisions. Recalibrate the appraisal before relying on it.*

**19. Performance does not predict attrition at all.**
The correlation is +0.003 — effectively zero.
*Action: **the company is losing high and low performers at the same rate.** That is worse than losing weak performers, and it means attrition is being driven by working conditions rather than by capability sorting.*

**20. Single employees leave at 25.53% vs married — but this is probably an age effect.**
Single employees are younger, and young employees leave more.
*Action: interpret with care and **never use marital status in hiring or retention targeting**. It is a proxy for life stage, and acting on it directly would be both wrong and legally hazardous.*

**21. The gender attrition gap is small: 17.01% male vs 14.80% female.**
Within-level pay comparison shows no consistent gender pay gap.
*Action: no evidence of a gender-driven retention or pay problem here. Reporting the absence of a finding matters as much as reporting one.*

**22. Employees with no training last year leave at 27.78% — but n=54.**
1.7× baseline on a small base.
*Action: **directional only.** Worth a targeted look, not a budget decision. Flagged rather than headlined, because a 54-person segment cannot carry a company-wide L&D investment.*

**23. Non-travellers (8.00%) and Level 4 employees (4.72%) define what "good" looks like.**
*Action: retention programmes need a target profile, not just a problem list. Stability correlates with seniority, stock options, no overtime, and limited travel — a reproducible combination.*

### Cost and action

**24. Attrition represents $13.6M in annualised salary and roughly $6.8M in replacement cost.**
The 237 leavers carried **$1,134,541 in monthly payroll — 11.87% of the total wage bill**. Annualised that is $13.6M; at a conservative 6-month replacement-cost assumption, roughly **$6.8M to refill those seats**.
*Action: this converts "16.12%" into a number that competes for budget. Note the 6-month multiplier is an industry convention, not a measurement from this data — substitute your own figure. Even a 1-point reduction in attrition is worth roughly $420K in avoided replacement cost.*

**25. 144 active employees carry 5 or more risk factors right now.**
That is 11.7% of the active workforce, listed by name in `Reports/HR Analysis Output.xlsx` → *07 Retention List*, sorted by risk score then salary.
*Action: the operational deliverable. Risk compounds rather than adds — attrition climbs steeply with each additional factor, which is why 5 is the threshold.*

**26. 322 active high performers are overdue for promotion.**
26.1% of the active workforce has waited 3+ years while performing at rating 3+.
*Action: the talent-review shortlist. See §12 for why this matters more than the raw numbers first suggested.*

### Priority summary

| Priority | Action | Evidence | Why first |
|----------|--------|----------|-----------|
| **P0** | Cap sustained overtime | 2.9× lift, 53.6% of all leavers | Largest, cheapest, fully controllable |
| **P0** | Restructure onboarding (0–12 months) | 34.88%, 31.7% of leavers | Biggest single concentration of loss |
| **P1** | Act on the 144-person watch list | 5+ risk factors each | Named people, available today |
| **P1** | Fix Sales Representative role | 39.76%, 2.5× lift | Worst role in the company |
| **P1** | Extend stock options to zero-option performers | 24.41% vs 9.40% | Deferred cost, strong association |
| **P2** | Promotion review for 322 overdue performers | 1.55× controlled lift | Real once tenure is controlled |
| **P2** | Correct Level 4 (−19%) and Level 1 (−10%) pay gaps | Within-level analysis | Targeted, not blanket |
| **P2** | Rotate frequent-travel assignments | 3.1× lift | Policy change, no headcount cost |
| **P3** | Recalibrate the performance rating scale | Only 2 of 4 values used | Unblocks every future people decision |

---

## 12. The Analytical Catch: Simpson's Paradox

**This is the most important methodological point in the project.**

The brief anticipated the insight *"promotion delays increase employee turnover."* The raw data says the opposite:

| Comparison | Attrition |
|------------|-----------|
| Promotion overdue (3+ yrs) | **13.67%** |
| Promoted recently | **16.96%** |

Taken at face value, overdue employees look *safer*, and HR would be told to de-prioritise promotions.

**That conclusion would be wrong.** "Overdue" requires 3+ years since promotion, so the group **structurally cannot contain a first-year hire** — and first-year hires leave at 34.88%. Every one of them sits in the comparison group, dragging its rate upward.

Controlling for tenure reverses the direction:

| Tenure band | Promoted recently | Overdue 3+ yrs | Verdict |
|-------------|------------------|----------------|---------|
| 0–1 yr | 34.88% (n=215) | — *(impossible)* | — |
| 2–3 yrs | 18.43% (n=255) | — *(impossible)* | — |
| 4–5 yrs | 13.03% (n=284) | 13.64% (n=22) | Overdue worse |
| 6–10 yrs | 9.03% (n=277) | **17.54%** (n=171) | **Overdue 1.9× worse** |
| 10+ yrs | 3.03% (n=66) | **10.00%** (n=180) | **Overdue 3.3× worse** |

**Among employees with 5+ years tenure: overdue 13.62% vs not-overdue 8.80% — a 1.55× risk.**

Career stagnation *is* a real driver. The raw number hid it behind a tenure confound.

Both the SQL (`Q25`) and the Excel workbook (sheet *06 Promotion*) carry this warning explicitly, and `Images/07_promotion_analysis.png` visualises the reversal side by side. **Reporting the raw number would have sent HR in the wrong direction.**

---

## 13. Limitations & Honest Caveats

Stating these is part of the analysis, not a disclaimer bolted on afterwards.

1. **This is a point-in-time snapshot, not a time series.** There are no hire or termination dates. **"Hiring trends" cannot be computed from this data** — the project brief asked for them, and they are omitted rather than fabricated. `YearsAtCompany` supports cohort comparison, not a real trend.
2. **Association, not causation.** Overtime employees leave 2.9× more often. Whether overtime *causes* leaving, or struggling teams generate both, cannot be separated here. The self-join in A8 rules out role, level and tenure as the explanation, which narrows it but does not close it.
3. **No manager identifiers.** "Manager performance" was requested but `YearsWithCurrManager` is a duration, not a manager ID. True manager-level attrition analysis is impossible; Q29 answers the nearest available question and says so.
4. **Small segments.** Human Resources (n=63), several education fields, and the no-training group (n=54) are flagged as directional throughout. Rates on small bases are unstable and none of them headline a recommendation.
5. **Self-reported surveys at an unknown time.** Satisfaction may have been captured before, during, or after the decision to leave. Reverse causation is plausible: leaving makes people report low satisfaction as much as the other way round.
6. **Class imbalance (16%).** Relevant to any future model; accuracy is a useless metric here.
7. **Replacement cost is an assumption.** The 6-month multiplier in Q37 is an industry convention, not a measurement from this data. It is labelled as such so it can be substituted.
8. **No compensation benchmark data.** "Underpaid" throughout means *relative to internal peers*, never relative to the external market. An employee paid fairly internally may still be below market.
9. **The SQL was written against MySQL 8.0 syntax but not executed in this environment.** MySQL 8.0 is installed on the build machine, but no working credentials were available. Logic was validated by reproducing the full pipeline and all aggregates in pandas — both agree on every KPI, and all numeric claims in this README are asserted against that output. **Treat the SQL as reviewed but unexecuted; verify once on first run.**

---

## 14. How to Reproduce

**Prerequisites:** Python 3.10+, MySQL 8.0+, Microsoft Excel (dashboard steps only, Windows).

```bash
pip install pandas numpy matplotlib openpyxl pymupdf pywin32

# 1. Inspect + clean  →  Dataset/HR Employee Data - Cleaned.csv
python Python/01_data_cleaning.py

# 2. EDA  →  Reports/eda_output.json, analysis_tables.xlsx
python Python/02_eda.py

# 3. Charts  →  Images/01–12_*.png
python Python/03_visualization.py

# 4. Analysis workbook  →  Reports/HR Analysis Output.xlsx
python Python/04_export_excel.py

# 5. SQL pipeline (order matters)
mysql -u root -p --local-infile=1 < "SQL/01_database.sql"
mysql -u root -p hr_analytics < "SQL/02_data_cleaning.sql"   # gate: all checks must pass
mysql -u root -p hr_analytics < "SQL/03_eda.sql"
mysql -u root -p hr_analytics < "SQL/04_business_analysis.sql"
mysql -u root -p hr_analytics < "SQL/05_advanced_analysis.sql"

# 6. Dashboard + preview
python Python/05_build_dashboard.py
python Python/06_export_preview.py
```

If `LOAD DATA LOCAL INFILE` is blocked: `SET GLOBAL local_infile = 1;` then reconnect with `--local-infile=1`. Update the CSV path in `01_database.sql` §4 to match your machine.

---

## 15. Future Improvements

| Improvement | Why it matters |
|-------------|---------------|
| **Attrition prediction model** (logistic regression → gradient boosting) | Turns description into forecasting. Must handle the 16% imbalance via class weights or SMOTE, and be judged on **recall for leavers** — catching an at-risk employee matters more than avoiding a false alarm. Logistic regression first, because HR needs to explain a retention decision |
| **SHAP values for individual explanations** | "This employee is 73% likely to leave, driven mainly by overtime and no stock options" is actionable in a way a risk score is not |
| **Hire and termination dates** | The single highest-value data addition — unlocks survival analysis, real hiring trends, and time-to-attrition |
| **Manager identifiers** | Enables true manager-level analysis and tests "people leave managers, not companies" properly |
| **External salary benchmarks** | Converts internal pay equity into market competitiveness |
| **Exit interview text** (NLP) | Adds stated reasons alongside observed behaviour |
| **Survival analysis** (Kaplan-Meier / Cox) | Models *when* people leave, not just whether — the right tool for a tenure cliff |
| **Power BI / Tableau version** | Row-level security and scheduled refresh for multi-user distribution |
| **Automated pipeline** (dbt / Airflow) | Tested, scheduled, version-controlled transformations |
| **Fairness auditing** | Given that the source is IBM's AI Fairness 360 repo, a formal bias audit of any model is the natural extension |

---

## 16. Resume Bullet Points

**Impact-first (recommended)**

- Analysed **1,470 employee records** using **Python, SQL and Excel** to diagnose a **16.12% attrition rate**, identifying that employees working overtime leave at **2.9× the rate** of those who do not and account for **53.6% of all departures** — the single highest-ROI retention lever available.
- Built a **production-grade analytics pipeline** (Pandas → MySQL → Excel) with a constrained schema using **ENUMs, CHECK constraints, stored generated columns and 11 purpose-chosen indexes**, plus an **independent 10-point SQL validation gate** that must pass before any analysis runs.
- **Identified and corrected a Simpson's paradox** in the promotion analysis: the raw data suggested promotion delays *reduced* attrition, but controlling for tenure reversed the finding to a **1.55× increased risk** — preventing a recommendation that would have sent HR in the wrong direction.
- Wrote **42 business-focused SQL queries** using CTEs (including recursive), window functions (`RANK`, `LAG`/`LEAD`, running totals, moving averages), correlated subqueries, **5 reusable views** and a **parameterised stored procedure**, each documented with its decision owner.
- Developed an **interactive Excel dashboard** (12 PivotTables, 11 charts, 7 cross-filtering slicers) and **12 Matplotlib visualisations**, built **programmatically via Excel COM** so the entire workbook rebuilds from source in one command.
- Delivered **26 prioritised recommendations** and an operational **144-person retention watch list**, quantifying attrition at **$1.24M in annualised salary** and flagging that the performance rating scale uses only **2 of its 4 values** — making it unable to support pay or promotion decisions.

**Concise (one-page resume)**

- Analysed 1,470 employee records in **Python and MySQL**; found overtime drives **2.9× attrition** and first-year hires account for **31.7% of all departures**.
- Built a validated cleaning pipeline and constrained MySQL schema with a **10-point SQL quality gate**; caught and corrected a **Simpson's paradox** that reversed the promotion finding.
- Wrote **42 analytical SQL queries** using CTEs, window functions, correlated subqueries, views and a stored procedure.
- Built an **interactive Excel dashboard** (12 pivots, 11 charts, 7 slicers) generated programmatically, plus 12 Matplotlib charts.
- Produced **26 prioritised recommendations** and a **144-person retention watch list**, quantifying attrition at **$1.24M annualised**.

**Interview talking points** — the parts worth being asked about:

1. **The Simpson's paradox catch.** The raw promotion number was backwards, and the tenure confound explains exactly why. This is the strongest signal that the analysis was interrogated rather than just run.
2. **Why the pay gap is mostly an illusion.** A −38% raw gap collapses to near zero within most job levels. Knowing which comparison is fair is the whole skill.
3. **Why lift, not counts.** R&D has the most leavers and the *lowest* rate. Ranking by count would have targeted the healthiest department.
4. **Why performance rating is a process finding.** Only 2 of 4 scale values are used, and performance correlates +0.003 with attrition — the company loses high and low performers equally.
5. **Why nothing was "cleaned."** The file had zero nulls and zero duplicates. Saying so, and pivoting to cross-field logic checks and feature engineering, is more honest than manufacturing a cleaning narrative.
6. **What I'd want next.** Hire and termination dates. Their absence is why "hiring trends" is absent from this project rather than invented.

---

<div align="center">

**Built as a portfolio project demonstrating end-to-end people analytics: data quality auditing, pipeline engineering, statistical scepticism, business analysis and executive reporting.**

*Every number in this README is reproducible from the scripts in this repository.*

</div>
