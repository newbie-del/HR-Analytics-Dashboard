"""
HR ANALYTICS  |  02 - EXPLORATORY DATA ANALYSIS
===============================================

Steps 4 and 7: baseline workforce KPIs, then the driver analysis that answers
"who leaves, and why?".

INPUT   Dataset/HR Employee Data - Cleaned.csv
OUTPUT  Reports/eda_output.json        machine-readable facts (drives README)
        Reports/analysis_tables.xlsx   every aggregate table
        console                        readable EDA summary

METHOD NOTE - how attrition drivers are ranked
----------------------------------------------
Every driver below is measured as a LIFT: the segment's attrition rate divided
by the 16.12% company baseline. A lift of 2.0 means that group leaves at twice
the company rate.

Lift is used instead of raw counts because raw counts always flatter the
biggest department. R&D has the most leavers simply because it has the most
people; that is a headcount fact, not an insight. Lift answers the question a
manager actually has: "is this group unusually risky?"

Small segments are reported with their base size, and any segment under 30
employees is flagged as directional only.

Run: python Python/02_eda.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "Dataset" / "HR Employee Data - Cleaned.csv"
REPORTS = ROOT / "Reports"
REPORTS.mkdir(exist_ok=True)

MIN_BASE = 30          # below this, a rate is directional only

df = pd.read_csv(CLEAN)
BASELINE = df.AttritionFlag.mean()
tables: dict[str, pd.DataFrame] = {}


def rule(title: str) -> None:
    print(f"\n{'='*72}\n{title}\n{'='*72}")


def attrition_by(col: str, sort_by_rate: bool = True) -> pd.DataFrame:
    """Attrition rate, lift vs baseline, and base size for one dimension."""
    g = df.groupby(col, observed=True).agg(
        headcount=("EmployeeNumber", "count"),
        leavers=("AttritionFlag", "sum"),
        attrition_rate=("AttritionFlag", "mean"),
        avg_income=("MonthlyIncome", "mean"),
        avg_age=("Age", "mean"),
        avg_tenure=("YearsAtCompany", "mean"),
        avg_satisfaction=("JobSatisfaction", "mean"),
    ).reset_index()
    g["attrition_rate"] = (100 * g.attrition_rate).round(2)
    g["lift_vs_baseline"] = (g.attrition_rate / (100 * BASELINE)).round(2)
    g["pct_of_headcount"] = (100 * g.headcount / len(df)).round(2)
    g["pct_of_leavers"] = (100 * g.leavers / df.AttritionFlag.sum()).round(2)
    g["small_base"] = np.where(g.headcount < MIN_BASE, "YES - directional", "")
    for c in ["avg_income", "avg_age", "avg_tenure", "avg_satisfaction"]:
        g[c] = g[c].round(2)
    return g.sort_values("attrition_rate" if sort_by_rate else col,
                         ascending=False).reset_index(drop=True)


# ===========================================================================
# 1. WORKFORCE KPIs
# ===========================================================================
rule("1. WORKFORCE KPIs")

kpis = {
    "total_employees": len(df),
    "active_employees": int((df.AttritionFlag == 0).sum()),
    "leavers": int(df.AttritionFlag.sum()),
    "attrition_rate": round(100 * BASELINE, 2),
    "retention_rate": round(100 * (1 - BASELINE), 2),
    "avg_salary": round(df.MonthlyIncome.mean(), 2),
    "median_salary": round(df.MonthlyIncome.median(), 2),
    "total_monthly_payroll": int(df.MonthlyIncome.sum()),
    "avg_age": round(df.Age.mean(), 1),
    "avg_years_at_company": round(df.YearsAtCompany.mean(), 2),
    "avg_total_experience": round(df.TotalWorkingYears.mean(), 2),
    "avg_job_satisfaction": round(df.JobSatisfaction.mean(), 2),
    "avg_environment_satisfaction": round(df.EnvironmentSatisfaction.mean(), 2),
    "avg_worklife_balance": round(df.WorkLifeBalance.mean(), 2),
    "avg_performance_rating": round(df.PerformanceRating.mean(), 2),
    "departments": df.Department.nunique(),
    "job_roles": df.JobRole.nunique(),
    "education_fields": df.EducationField.nunique(),
    "pct_male": round(100 * (df.Gender == "Male").mean(), 2),
    "pct_female": round(100 * (df.Gender == "Female").mean(), 2),
    "pct_overtime": round(100 * df.OverTimeFlag.mean(), 2),
    "pct_promotion_overdue": round(100 * df.PromotionOverdue.mean(), 2),
}
for k, v in kpis.items():
    print(f"  {k:<32} {v:,}" if isinstance(v, (int, float)) else f"  {k:<32} {v}")

tables["kpis"] = pd.DataFrame([kpis])

# Gender & education distribution
tables["gender"] = attrition_by("Gender")
tables["education"] = attrition_by("EducationLabel")
tables["education_field"] = attrition_by("EducationField")


# ===========================================================================
# 2. ATTRITION DRIVERS - ranked by lift
# ===========================================================================
rule("2. ATTRITION DRIVERS (lift vs 16.12% baseline)")

DIMENSIONS = {
    "department": "Department",
    "job_role": "JobRole",
    "overtime": "OverTime",
    "age_band": "AgeBand",
    "salary_slab": "SalarySlab",
    "tenure_band": "TenureBand",
    "job_satisfaction": "JobSatisfactionLabel",
    "environment_satisfaction": "EnvironmentSatisfactionLabel",
    "worklife_balance": "WorkLifeBalanceLabel",
    "job_involvement": "JobInvolvementLabel",
    "relationship_satisfaction": "RelationshipSatisfactionLabel",
    "business_travel": "BusinessTravel",
    "marital_status": "MaritalStatus",
    "distance_band": "DistanceBand",
    "job_level": "JobLevel",
    "stock_option": "StockOptionLevel",
    "training": "TrainingTimesLastYear",
    "performance": "PerformanceRatingLabel",
    "num_companies": "NumCompaniesWorked",
    "promotion_overdue": "PromotionOverdue",
}
for name, col in DIMENSIONS.items():
    tables[name] = attrition_by(col)

# Print the highest-risk segment of each major dimension
for name in ["department", "job_role", "overtime", "age_band", "salary_slab",
             "tenure_band", "job_satisfaction", "business_travel",
             "marital_status", "job_level"]:
    t = tables[name]
    top = t.iloc[0]
    dim = t.columns[0]
    flag = "  [small base]" if top.headcount < MIN_BASE else ""
    print(f"  {dim:<30} worst = {str(top[dim]):<22} "
          f"{top.attrition_rate:5.2f}%  lift {top.lift_vs_baseline:.2f}x  "
          f"(n={top.headcount}){flag}")


# ===========================================================================
# 3. THE OVERTIME EFFECT - the single strongest lever
# ===========================================================================
rule("3. OVERTIME")

ot = df.groupby("OverTime").AttritionFlag.agg(["count", "sum", "mean"])
ot_yes, ot_no = ot.loc["Yes", "mean"], ot.loc["No", "mean"]
overtime_facts = {
    "overtime_headcount": int(ot.loc["Yes", "count"]),
    "overtime_pct_of_workforce": round(100 * ot.loc["Yes", "count"] / len(df), 2),
    "overtime_attrition": round(100 * ot_yes, 2),
    "no_overtime_attrition": round(100 * ot_no, 2),
    "overtime_multiple": round(ot_yes / ot_no, 2),
    "overtime_share_of_leavers": round(
        100 * df[df.OverTimeFlag == 1].AttritionFlag.sum() / df.AttritionFlag.sum(), 2),
}
for k, v in overtime_facts.items():
    print(f"  {k:<32} {v}")

# Overtime x satisfaction - the compounding effect
ot_sat = df.pivot_table(index="JobSatisfactionLabel", columns="OverTime",
                        values="AttritionFlag", aggfunc="mean").round(4) * 100
ot_sat_n = df.pivot_table(index="JobSatisfactionLabel", columns="OverTime",
                          values="AttritionFlag", aggfunc="count")
print("\n  Attrition % by satisfaction x overtime (n in brackets):")
for idx in ot_sat.index:
    print(f"    {idx:<16} No OT {ot_sat.loc[idx,'No']:5.1f}% (n={ot_sat_n.loc[idx,'No']:3d})"
          f"   OT {ot_sat.loc[idx,'Yes']:5.1f}% (n={ot_sat_n.loc[idx,'Yes']:3d})")
tables["overtime_x_satisfaction"] = ot_sat.reset_index()

worst_combo = df[(df.OverTimeFlag == 1) & (df.JobSatisfaction == 1)]
overtime_facts["ot_lowsat_attrition"] = round(100 * worst_combo.AttritionFlag.mean(), 2)
overtime_facts["ot_lowsat_headcount"] = len(worst_combo)
print(f"\n  Overtime + low satisfaction: {overtime_facts['ot_lowsat_attrition']}% "
      f"attrition (n={len(worst_combo)}) — "
      f"{overtime_facts['ot_lowsat_attrition']/(100*BASELINE):.1f}x baseline")


# ===========================================================================
# 4. COMPENSATION
# ===========================================================================
rule("4. COMPENSATION")

dept_salary = df.groupby("Department").agg(
    headcount=("EmployeeNumber", "count"),
    avg_income=("MonthlyIncome", "mean"),
    median_income=("MonthlyIncome", "median"),
    min_income=("MonthlyIncome", "min"),
    max_income=("MonthlyIncome", "max"),
    total_payroll=("MonthlyIncome", "sum"),
    attrition_rate=("AttritionFlag", "mean"),
).round(2).reset_index()
dept_salary["attrition_rate"] = (100 * dept_salary.attrition_rate).round(2)
tables["department_salary"] = dept_salary
print(dept_salary.to_string(index=False))

# Pay of leavers vs stayers, controlled for job level.
# The uncontrolled comparison is misleading - leavers skew junior, so they
# earn less by definition. The within-level comparison is the honest test.
pay_gap = df.groupby(["JobLevel", "Attrition"]).MonthlyIncome.median().unstack()
pay_gap["gap_pct"] = (100 * (pay_gap["Yes"] / pay_gap["No"] - 1)).round(2)
tables["pay_gap_by_level"] = pay_gap.reset_index()
print("\n  Median income, leavers vs stayers, WITHIN job level:")
print(pay_gap.to_string())

comp_facts = {
    "leaver_median_income": round(df[df.AttritionFlag == 1].MonthlyIncome.median(), 2),
    "stayer_median_income": round(df[df.AttritionFlag == 0].MonthlyIncome.median(), 2),
    "raw_pay_gap_pct": round(100 * (
        df[df.AttritionFlag == 1].MonthlyIncome.median()
        / df[df.AttritionFlag == 0].MonthlyIncome.median() - 1), 2),
    "below_level_median_attrition": round(
        100 * df[df.BelowLevelMedian == 1].AttritionFlag.mean(), 2),
    "at_or_above_level_median_attrition": round(
        100 * df[df.BelowLevelMedian == 0].AttritionFlag.mean(), 2),
}
for k, v in comp_facts.items():
    print(f"  {k:<36} {v}")


# ===========================================================================
# 5. PROMOTION & CAREER STAGNATION
# ===========================================================================
rule("5. PROMOTION")

promo = df.groupby("YearsSinceLastPromotion").agg(
    headcount=("EmployeeNumber", "count"),
    attrition_rate=("AttritionFlag", "mean"),
).reset_index()
promo["attrition_rate"] = (100 * promo.attrition_rate).round(2)
tables["promotion_years"] = promo
print(promo.head(10).to_string(index=False))

promo_facts = {
    "overdue_headcount": int(df.PromotionOverdue.sum()),
    "overdue_pct": round(100 * df.PromotionOverdue.mean(), 2),
    "overdue_attrition": round(100 * df[df.PromotionOverdue == 1].AttritionFlag.mean(), 2),
    "recent_promo_attrition": round(100 * df[df.PromotionOverdue == 0].AttritionFlag.mean(), 2),
}

# ---------------------------------------------------------------------------
# SIMPSON'S PARADOX - the promotion finding reverses when tenure is controlled
# ---------------------------------------------------------------------------
# The raw comparison says promotion-overdue employees leave LESS (13.67% vs
# 16.96%), which contradicts everything known about career stagnation. It is a
# confound, not a discovery:
#
#   "Overdue" requires >= 3 years since promotion, so the group STRUCTURALLY
#   cannot contain a first-year hire - and first-year hires leave at 34.9%.
#   The comparison group is therefore stuffed with the highest-risk population
#   in the company, which drags its rate above the overdue group's.
#
# Controlling for tenure reverses the direction. This is the single most
# important methodological point in the project: reporting the raw number
# would have sent HR to de-prioritise promotions, which is the wrong call.
tenure_ctrl = df[df.YearsAtCompany >= 5]
promo_facts["controlled_note"] = "compared within 5+ years tenure"
promo_facts["overdue_attrition_5yr"] = round(
    100 * tenure_ctrl[tenure_ctrl.PromotionOverdue == 1].AttritionFlag.mean(), 2)
promo_facts["not_overdue_attrition_5yr"] = round(
    100 * tenure_ctrl[tenure_ctrl.PromotionOverdue == 0].AttritionFlag.mean(), 2)
promo_facts["overdue_lift_controlled"] = round(
    promo_facts["overdue_attrition_5yr"] / promo_facts["not_overdue_attrition_5yr"], 2)
promo_facts["overdue_n_5yr"] = int((tenure_ctrl.PromotionOverdue == 1).sum())
promo_facts["not_overdue_n_5yr"] = int((tenure_ctrl.PromotionOverdue == 0).sum())

# Within-tenure-band breakdown, so the reversal is visible band by band.
band = df.pivot_table(index="TenureBand", columns="PromotionOverdue",
                      values="AttritionFlag", aggfunc=["mean", "count"],
                      observed=True)
band_tbl = pd.DataFrame({
    "TenureBand": band.index,
    "not_overdue_rate": (100 * band[("mean", 0)]).round(2).values,
    "not_overdue_n": band[("count", 0)].values,
    "overdue_rate": (100 * band[("mean", 1)]).round(2).values,
    "overdue_n": band[("count", 1)].values,
})
tables["promotion_tenure_controlled"] = band_tbl
print("\n  SIMPSON'S PARADOX CHECK - attrition % by promotion status, "
      "within tenure band:")
print(band_tbl.to_string(index=False))
print(f"\n  Raw (misleading):  overdue {promo_facts['overdue_attrition']}% vs "
      f"not-overdue {promo_facts['recent_promo_attrition']}%  -> overdue looks SAFER")
print(f"  Controlled (5+ yr): overdue {promo_facts['overdue_attrition_5yr']}% vs "
      f"not-overdue {promo_facts['not_overdue_attrition_5yr']}%  -> overdue is "
      f"{promo_facts['overdue_lift_controlled']}x RISKIER")

# A cleaner stagnation proxy: stuck in the SAME ROLE for a long time.
df["RoleStuck"] = (df.YearsInCurrentRole >= 7).astype(int)
promo_facts["role_stuck_attrition"] = round(
    100 * df[df.RoleStuck == 1].AttritionFlag.mean(), 2)
promo_facts["role_mobile_attrition"] = round(
    100 * df[df.RoleStuck == 0].AttritionFlag.mean(), 2)

# Employees due for promotion AND high performing - the retention shortlist
eligible = df[(df.PromotionOverdue == 1) & (df.PerformanceRating >= 3)
              & (df.AttritionFlag == 0)]
promo_facts["promotion_eligible_active"] = len(eligible)
promo_facts["promotion_eligible_pct"] = round(100 * len(eligible)
                                              / (df.AttritionFlag == 0).sum(), 2)
for k, v in promo_facts.items():
    print(f"  {k:<32} {v}")
tables["promotion_eligible"] = (
    eligible[["EmployeeNumber", "Department", "JobRole", "JobLevel",
              "YearsAtCompany", "YearsSinceLastPromotion", "MonthlyIncome",
              "PerformanceRating", "JobSatisfaction", "OverTime"]]
    .sort_values("YearsSinceLastPromotion", ascending=False).head(50))


# ===========================================================================
# 6. TENURE - when do people leave?
# ===========================================================================
rule("6. TENURE")

tenure = df.groupby("YearsAtCompany").agg(
    headcount=("EmployeeNumber", "count"),
    leavers=("AttritionFlag", "sum"),
    attrition_rate=("AttritionFlag", "mean"),
).reset_index()
tenure["attrition_rate"] = (100 * tenure.attrition_rate).round(2)
tables["tenure_curve"] = tenure
print(tenure.head(8).to_string(index=False))

first_year = df[df.YearsAtCompany <= 1]
tenure_facts = {
    "first_year_headcount": len(first_year),
    "first_year_attrition": round(100 * first_year.AttritionFlag.mean(), 2),
    "first_year_share_of_leavers": round(
        100 * first_year.AttritionFlag.sum() / df.AttritionFlag.sum(), 2),
    "median_tenure_leavers": float(df[df.AttritionFlag == 1].YearsAtCompany.median()),
    "median_tenure_stayers": float(df[df.AttritionFlag == 0].YearsAtCompany.median()),
}
for k, v in tenure_facts.items():
    print(f"  {k:<32} {v}")


# ===========================================================================
# 7. CORRELATION with attrition
# ===========================================================================
rule("7. CORRELATION WITH ATTRITION")

num = df.select_dtypes(include=np.number)
corr = num.corr(numeric_only=True)["AttritionFlag"].drop(
    ["AttritionFlag", "EmployeeNumber"]).sort_values()
tables["correlation_with_attrition"] = corr.reset_index().rename(
    columns={"index": "variable", "AttritionFlag": "correlation"}).round(4)
print("  Strongest NEGATIVE (protective — higher value, less attrition):")
for k, v in corr.head(8).items():
    print(f"    {k:<28} {v:+.3f}")
print("  Strongest POSITIVE (risk — higher value, more attrition):")
for k, v in corr.tail(8).items():
    print(f"    {k:<28} {v:+.3f}")
print("\n  NOTE: these are linear correlations on an imbalanced binary target,")
print("  so magnitudes are small by construction. They rank drivers; they do")
print("  not measure effect size, and none of them establishes causation.")

tables["correlation_matrix"] = num.corr(numeric_only=True).round(3).reset_index()


# ===========================================================================
# 8. DEPARTMENT SCORECARD
# ===========================================================================
rule("8. DEPARTMENT SCORECARD")

dept = df.groupby("Department").agg(
    headcount=("EmployeeNumber", "count"),
    leavers=("AttritionFlag", "sum"),
    attrition_rate=("AttritionFlag", "mean"),
    avg_income=("MonthlyIncome", "mean"),
    avg_age=("Age", "mean"),
    avg_tenure=("YearsAtCompany", "mean"),
    avg_satisfaction=("JobSatisfaction", "mean"),
    avg_worklife=("WorkLifeBalance", "mean"),
    pct_overtime=("OverTimeFlag", "mean"),
    pct_promo_overdue=("PromotionOverdue", "mean"),
    avg_performance=("PerformanceRating", "mean"),
).reset_index()
for c in ["attrition_rate", "pct_overtime", "pct_promo_overdue"]:
    dept[c] = (100 * dept[c]).round(2)
for c in ["avg_income", "avg_age", "avg_tenure", "avg_satisfaction",
          "avg_worklife", "avg_performance"]:
    dept[c] = dept[c].round(2)
dept["lift"] = (dept.attrition_rate / (100 * BASELINE)).round(2)
dept = dept.sort_values("attrition_rate", ascending=False)
tables["department_scorecard"] = dept
print(dept.to_string(index=False))


# ===========================================================================
# 9. HEADLINE FACTS -> JSON
# ===========================================================================
def top_row(name: str) -> dict:
    t = tables[name]
    r = t.iloc[0]
    return {"segment": str(r.iloc[0]), "rate": float(r.attrition_rate),
            "lift": float(r.lift_vs_baseline), "n": int(r.headcount)}


facts = {
    **kpis, **overtime_facts, **comp_facts, **promo_facts, **tenure_facts,
    "worst_department": top_row("department"),
    "best_department": {
        "segment": str(tables["department"].iloc[-1].iloc[0]),
        "rate": float(tables["department"].iloc[-1].attrition_rate),
        "lift": float(tables["department"].iloc[-1].lift_vs_baseline),
        "n": int(tables["department"].iloc[-1].headcount)},
    "worst_job_role": top_row("job_role"),
    "worst_age_band": top_row("age_band"),
    "worst_salary_slab": top_row("salary_slab"),
    "worst_tenure_band": top_row("tenure_band"),
    "worst_travel": top_row("business_travel"),
    "worst_marital": top_row("marital_status"),
    "worst_joblevel": top_row("job_level"),
    "lowsat_attrition": float(tables["job_satisfaction"].iloc[0].attrition_rate),
    "lowenv_attrition": float(tables["environment_satisfaction"].iloc[0].attrition_rate),
    "lowwlb_attrition": float(tables["worklife_balance"].iloc[0].attrition_rate),
    "baseline": round(100 * BASELINE, 2),
    "top_positive_corr": {k: round(float(v), 4) for k, v in corr.tail(5).items()},
    "top_negative_corr": {k: round(float(v), 4) for k, v in corr.head(5).items()},
}

# Stock option level 0 - a frequently missed but strong driver
so = tables["stock_option"]
facts["stock_option_0"] = {
    "rate": float(so[so.StockOptionLevel == 0].attrition_rate.iloc[0]),
    "n": int(so[so.StockOptionLevel == 0].headcount.iloc[0])}

# Training: zero sessions last year
tr = tables["training"]
facts["no_training"] = {
    "rate": float(tr[tr.TrainingTimesLastYear == 0].attrition_rate.iloc[0]),
    "n": int(tr[tr.TrainingTimesLastYear == 0].headcount.iloc[0])}

(REPORTS / "eda_output.json").write_text(
    json.dumps(facts, indent=2, default=str), encoding="utf-8")

with pd.ExcelWriter(REPORTS / "analysis_tables.xlsx", engine="openpyxl") as xl:
    for name, t in tables.items():
        t.to_excel(xl, sheet_name=name[:31], index=False)

rule("SAVED")
print(f"  {REPORTS/'eda_output.json'}")
print(f"  {REPORTS/'analysis_tables.xlsx'}  ({len(tables)} sheets)")
