"""
HR ANALYTICS  |  07 - CLAIM VERIFICATION
========================================

Asserts every numeric claim in README.md against the actual data.

Why this exists: the README states "every number is reproducible from the
scripts". That is either true or it is not, and the only way to know is to
check each claim mechanically. Two claims failed on the first run of the
equivalent script for a previous project; both were real errors.

Run: python Python/07_verify_claims.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
df = pd.read_csv(ROOT / "Dataset" / "HR Employee Data - Cleaned.csv")
raw = pd.read_csv(ROOT / "Dataset" / "HR Employee Data.csv", encoding="utf-8-sig")
f = json.loads((ROOT / "Reports" / "eda_output.json").read_text(encoding="utf-8"))
xl = pd.ExcelFile(ROOT / "Reports" / "analysis_tables.xlsx")

BASE = 100 * df.AttritionFlag.mean()
checks: list[tuple[bool, str, object, object]] = []


def chk(claim: str, actual, expected, tol: float = 0.02) -> None:
    try:
        ok = abs(float(actual) - float(expected)) <= tol
    except (TypeError, ValueError):
        ok = str(actual) == str(expected)
    checks.append((ok, claim, actual, expected))


def rate(mask) -> float:
    return round(100 * df[mask].AttritionFlag.mean(), 2)


def n(mask) -> int:
    return int(mask.sum())


# ---- headline KPIs --------------------------------------------------------
chk("total employees", len(df), 1470)
chk("raw columns", raw.shape[1], 35)
chk("cleaned columns", df.shape[1], 48)
chk("leavers", df.AttritionFlag.sum(), 237)
chk("stayers", (df.AttritionFlag == 0).sum(), 1233)
chk("attrition rate", BASE, 16.12)
chk("avg salary", df.MonthlyIncome.mean(), 6503, tol=1)
chk("median salary", df.MonthlyIncome.median(), 4919)
chk("total payroll", df.MonthlyIncome.sum(), 9559309)
chk("avg age", df.Age.mean(), 36.9, tol=0.1)
chk("avg tenure", df.YearsAtCompany.mean(), 7.0, tol=0.05)
chk("avg job satisfaction", df.JobSatisfaction.mean(), 2.73, tol=0.01)
chk("pct overtime", 100 * df.OverTimeFlag.mean(), 28.3, tol=0.1)
chk("total cells", raw.shape[0] * raw.shape[1], 51450)

# ---- data quality --------------------------------------------------------
chk("raw nulls", raw.isna().sum().sum(), 0)
chk("duplicate rows", raw.duplicated().sum(), 0)
chk("duplicate ids", raw.EmployeeNumber.duplicated().sum(), 0)
chk("constant cols dropped", sum(raw[c].nunique() == 1 for c in raw.columns), 3)
chk("cross-field violations",
    n(df.YearsInCurrentRole > df.YearsAtCompany)
    + n(df.YearsSinceLastPromotion > df.YearsAtCompany)
    + n(df.YearsWithCurrManager > df.YearsAtCompany)
    + n(df.YearsAtCompany > df.TotalWorkingYears), 0)
q1, q3 = df.MonthlyIncome.quantile(.25), df.MonthlyIncome.quantile(.75)
chk("high earners above IQR fence", n(df.MonthlyIncome > q3 + 1.5*(q3-q1)), 114)
pq1, pq3 = df.YearsSinceLastPromotion.quantile(.25), df.YearsSinceLastPromotion.quantile(.75)
chk("promo outliers above IQR fence",
    n(df.YearsSinceLastPromotion > pq3 + 1.5*(pq3-pq1)), 107)

# ---- overtime ------------------------------------------------------------
chk("overtime attrition", rate(df.OverTimeFlag == 1), 30.53)
chk("no-overtime attrition", rate(df.OverTimeFlag == 0), 10.44)
chk("overtime multiple", 30.53 / 10.44, 2.93, tol=0.01)
chk("overtime n", n(df.OverTimeFlag == 1), 416)
chk("no-overtime n", n(df.OverTimeFlag == 0), 1054)
chk("overtime share of leavers", f["overtime_share_of_leavers"], 53.59, tol=0.05)
chk("OT+lowsat attrition", f["ot_lowsat_attrition"], 35.71)
chk("OT+lowsat n", f["ot_lowsat_headcount"], 84)

# ---- tenure --------------------------------------------------------------
chk("first-year attrition", f["first_year_attrition"], 34.88)
chk("first-year n", f["first_year_headcount"], 215)
chk("first-year share of leavers", f["first_year_share_of_leavers"], 31.65)
chk("median tenure leavers", f["median_tenure_leavers"], 3.0)
chk("median tenure stayers", f["median_tenure_stayers"], 6.0)

# ---- segments ------------------------------------------------------------
chk("Sales Rep attrition", rate(df.JobRole == "Sales Representative"), 39.76)
chk("Sales Rep n", n(df.JobRole == "Sales Representative"), 83)
chk("age 18-25 attrition", rate(df.Age <= 25), 35.77)
chk("age 18-25 n", n(df.Age <= 25), 123)
chk("Sales dept attrition", rate(df.Department == "Sales"), 20.63)
chk("Sales dept n", n(df.Department == "Sales"), 446)
chk("R&D attrition", rate(df.Department == "Research & Development"), 13.84)
chk("R&D n", n(df.Department == "Research & Development"), 961)
chk("HR dept n", n(df.Department == "Human Resources"), 63)
chk("R&D share of leavers",
    round(100 * df[df.Department == "Research & Development"].AttritionFlag.sum()
          / df.AttritionFlag.sum(), 0), 56)
chk("Sales pct overtime",
    round(100 * df[df.Department == "Sales"].OverTimeFlag.mean(), 1), 28.7)

# ---- job level -----------------------------------------------------------
for lvl, expected in [(1, 26.34), (2, 9.74), (3, 14.68), (4, 4.72), (5, 7.25)]:
    chk(f"job level {lvl} attrition", rate(df.JobLevel == lvl), expected)
chk("job level 1 n", n(df.JobLevel == 1), 543)
chk("level1/level4 spread", 26.34 / 4.72, 5.6, tol=0.05)
fence = q3 + 1.5 * (q3 - q1)
chk("L4 high earners attrition",
    rate((df.MonthlyIncome > fence) & (df.JobLevel == 4)), 0.0)
chk("L4 high earners n", n((df.MonthlyIncome > fence) & (df.JobLevel == 4)), 45)

# ---- stock options / travel ---------------------------------------------
chk("stock option 0 attrition", rate(df.StockOptionLevel == 0), 24.41)
chk("stock option 0 n", n(df.StockOptionLevel == 0), 631)
chk("stock option 1 attrition", rate(df.StockOptionLevel == 1), 9.40)
chk("stock opt 0 pct of workforce",
    round(100 * (df.StockOptionLevel == 0).mean(), 0), 43)
chk("travel freq attrition", rate(df.BusinessTravel == "Travel Frequently"), 24.91)
chk("travel freq n", n(df.BusinessTravel == "Travel Frequently"), 277)
chk("non-travel attrition", rate(df.BusinessTravel == "Non-Travel"), 8.00)

# ---- satisfaction --------------------------------------------------------
chk("low WLB attrition", rate(df.WorkLifeBalance == 1), 31.25)
chk("low WLB n", n(df.WorkLifeBalance == 1), 80)
chk("low env attrition", rate(df.EnvironmentSatisfaction == 1), 25.35)
chk("low env n", n(df.EnvironmentSatisfaction == 1), 284)
chk("low env pct of workforce",
    round(100 * (df.EnvironmentSatisfaction == 1).mean(), 0), 19)
chk("role stuck attrition", f["role_stuck_attrition"], 10.52)
chk("role mobile attrition", f["role_mobile_attrition"], 18.88)

# ---- compensation -------------------------------------------------------
chk("leaver median income", f["leaver_median_income"], 3202)
chk("stayer median income", f["stayer_median_income"], 5204)
chk("raw pay gap", f["raw_pay_gap_pct"], -38.47, tol=0.05)
chk("leaver avg job level",
    round(df[df.AttritionFlag == 1].JobLevel.mean(), 1), 1.6)
chk("stayer avg job level",
    round(df[df.AttritionFlag == 0].JobLevel.mean(), 1), 2.1)
pg = xl.parse("pay_gap_by_level").set_index("JobLevel")
for lvl, expected in [(1, -10.37), (2, 0.22), (3, -0.96), (4, -19.09), (5, 1.80)]:
    chk(f"L{lvl} within-level pay gap", pg.loc[lvl, "gap_pct"], expected)
chk("below level median attrition", f["below_level_median_attrition"], 18.42)
chk("at/above level median attrition", f["at_or_above_level_median_attrition"], 13.84)
chk("below-median lift", 18.42 / 13.84, 1.33, tol=0.01)
chk("salary <3K attrition", rate(df.MonthlyIncome < 3000), 28.61)
chk("salary <3K n", n(df.MonthlyIncome < 3000), 395)

# ---- gender / marital ---------------------------------------------------
chk("male attrition", rate(df.Gender == "Male"), 17.01)
chk("female attrition", rate(df.Gender == "Female"), 14.80)
chk("single attrition", rate(df.MaritalStatus == "Single"), 25.53)

# ---- performance --------------------------------------------------------
chk("perf rating distinct values", df.PerformanceRating.nunique(), 2)
chk("perf 3 count", n(df.PerformanceRating == 3), 1244)
chk("perf 4 count", n(df.PerformanceRating == 4), 226)
chk("perf 3 attrition", rate(df.PerformanceRating == 3), 16.1, tol=0.06)
chk("perf 4 attrition", rate(df.PerformanceRating == 4), 16.4, tol=0.06)
chk("perf-attrition correlation",
    df[["PerformanceRating", "AttritionFlag"]].corr().iloc[0, 1], 0.003, tol=0.001)
chk("no-training attrition", f["no_training"]["rate"], 27.78)
chk("no-training n", f["no_training"]["n"], 54)

# ---- promotion / Simpson's paradox --------------------------------------
chk("raw overdue attrition", f["overdue_attrition"], 13.67)
chk("raw not-overdue attrition", f["recent_promo_attrition"], 16.96)
chk("controlled overdue (5+yr)", f["overdue_attrition_5yr"], 13.62)
chk("controlled not-overdue (5+yr)", f["not_overdue_attrition_5yr"], 8.80)
chk("controlled lift", f["overdue_lift_controlled"], 1.55)
chk("promo eligible active", f["promotion_eligible_active"], 322)
chk("promo eligible pct", f["promotion_eligible_pct"], 26.12)
band = xl.parse("promotion_tenure_controlled").set_index("TenureBand")
for tb, col, expected in [
        ("0-1 yr", "not_overdue_rate", 34.88), ("0-1 yr", "not_overdue_n", 215),
        ("2-3 yrs", "not_overdue_rate", 18.43), ("2-3 yrs", "not_overdue_n", 255),
        ("4-5 yrs", "not_overdue_rate", 13.03), ("4-5 yrs", "not_overdue_n", 284),
        ("4-5 yrs", "overdue_rate", 13.64), ("4-5 yrs", "overdue_n", 22),
        ("6-10 yrs", "not_overdue_rate", 9.03), ("6-10 yrs", "not_overdue_n", 277),
        ("6-10 yrs", "overdue_rate", 17.54), ("6-10 yrs", "overdue_n", 171),
        ("10+ yrs", "not_overdue_rate", 3.03), ("10+ yrs", "not_overdue_n", 66),
        ("10+ yrs", "overdue_rate", 10.00), ("10+ yrs", "overdue_n", 180)]:
    chk(f"paradox {tb} {col}", band.loc[tb, col], expected)
chk("6-10yr overdue ratio", 17.54 / 9.03, 1.9, tol=0.05)
chk("10+yr overdue ratio", 10.00 / 3.03, 3.3, tol=0.05)

# ---- cost / watch list --------------------------------------------------
lost = df[df.AttritionFlag == 1].MonthlyIncome.sum()
chk("leaver monthly payroll", lost, 1134541, tol=1)
chk("leaver payroll pct of total",
    round(100*lost/df.MonthlyIncome.sum(), 2), 11.87)
chk("annualised salary lost ($M)", lost * 12 / 1e6, 13.6, tol=0.05)
chk("6mo replacement cost ($M)", lost * 6 / 1e6, 6.8, tol=0.05)
chk("1pt attrition reduction value ($K)",
    (lost/237)*14.7*6/1000, 420, tol=15)

active = df[df.AttritionFlag == 0].copy()
active["RiskScore"] = (
    active.OverTimeFlag
    + (active.JobSatisfaction <= 2).astype(int)
    + (active.EnvironmentSatisfaction <= 2).astype(int)
    + (active.WorkLifeBalance <= 2).astype(int)
    + (active.YearsAtCompany <= 1).astype(int)
    + (active.StockOptionLevel == 0).astype(int)
    + (active.BusinessTravel == "Travel Frequently").astype(int)
    + active.PromotionOverdue
    + (active.MonthlyIncome < 3000).astype(int)
    + active.BelowLevelMedian)
chk("watch list size", (active.RiskScore >= 5).sum(), 144)
chk("watch list pct of active",
    round(100 * (active.RiskScore >= 5).mean(), 1), 11.7)

# ---- report -------------------------------------------------------------
bad = [c for c in checks if not c[0]]
print(f"CHECKED {len(checks)} claims  |  PASS {len(checks)-len(bad)}  |  FAIL {len(bad)}")
if bad:
    print("\nMISMATCHES:")
    for _, claim, a, e in bad:
        print(f"  {claim:42} actual={a}  readme={e}")
    sys.exit(1)
print("\nAll README claims verified against the data.")
