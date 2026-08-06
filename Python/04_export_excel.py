"""
HR ANALYTICS  |  04 - EXCEL EXPORT
==================================

Step 8: export the cleaned data and every analysis summary to a formatted
multi-sheet workbook using **OpenPyXL**.

INPUT   Dataset/HR Employee Data - Cleaned.csv
        Reports/eda_output.json
OUTPUT  Reports/HR Analysis Output.xlsx

SHEETS
  00 Read Me            provenance, definitions, caveats
  01 Summary            executive KPI block
  02 Cleaned Data       all 1,470 rows, frozen header, autofilter
  03 Department         department scorecard
  04 Attrition          every driver dimension, ranked by lift
  05 Salary             compensation analysis incl. within-level pay gap
  06 Promotion          promotion analysis + the Simpson's paradox check
  07 Retention List     named employees to act on (the deliverable HR uses)

DESIGN NOTE - why sheet 00 exists
---------------------------------
A workbook that lands in an inbox with no context gets misread. Sheet 00
states the source, the definition of every derived metric, and the caveats
BEFORE anyone reaches a number. Conditional formatting is used sparingly:
only on attrition rate and lift, where the colour genuinely encodes risk.

Run: python Python/04_export_excel.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.worksheet.table import Table, TableStyleInfo

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "Dataset" / "HR Employee Data - Cleaned.csv"
REPORTS = ROOT / "Reports"
OUT = REPORTS / "HR Analysis Output.xlsx"

# ---- Corporate styling ----------------------------------------------------
NAVY = "1F3A5F"
TEAL = "2E8B8B"
RED = "C4453C"
AMBER = "E8A33D"
LIGHT = "EEF2F6"
WHITE = "FFFFFF"
GREY = "8A94A0"

H1 = Font(name="Segoe UI", size=16, bold=True, color=NAVY)
H2 = Font(name="Segoe UI", size=11.5, bold=True, color=NAVY)
HDR_FONT = Font(name="Segoe UI", size=10, bold=True, color=WHITE)
BODY = Font(name="Segoe UI", size=10)
MUTED = Font(name="Segoe UI", size=9, color=GREY, italic=True)
HDR_FILL = PatternFill("solid", fgColor=NAVY)
THIN = Side(style="thin", color="D5DCE4")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

df = pd.read_csv(CLEAN)
facts = json.loads((REPORTS / "eda_output.json").read_text(encoding="utf-8"))
BASE = 100 * df.AttritionFlag.mean()

wb = Workbook()
wb.remove(wb.active)


def write_df(ws, frame: pd.DataFrame, start_row: int = 1,
             pct_cols: tuple[str, ...] = (), money_cols: tuple[str, ...] = (),
             table_name: str | None = None) -> int:
    """Write a DataFrame with a styled header. Returns the last row index."""
    for j, col in enumerate(frame.columns, 1):
        c = ws.cell(start_row, j, str(col))
        c.font, c.fill = HDR_FONT, HDR_FILL
        c.alignment = Alignment(horizontal="center", vertical="center",
                                wrap_text=True)
        c.border = BOX
    ws.row_dimensions[start_row].height = 30

    for i, row in enumerate(dataframe_to_rows(frame, index=False, header=False),
                            start_row + 1):
        for j, v in enumerate(row, 1):
            c = ws.cell(i, j, v)
            c.font, c.border = BODY, BOX
            name = frame.columns[j - 1]
            if name in pct_cols:
                c.number_format = "0.00\\%"
            elif name in money_cols:
                c.number_format = '"$"#,##0'
            elif isinstance(v, float):
                c.number_format = "0.00"
            elif isinstance(v, int):
                c.number_format = "#,##0"

    last = start_row + len(frame)
    # Column widths from the actual content, capped so one long text column
    # cannot push the rest off screen.
    for j, col in enumerate(frame.columns, 1):
        width = max(len(str(col)) + 2,
                    frame.iloc[:, j - 1].astype(str).str.len().max() + 2
                    if len(frame) else 10)
        ws.column_dimensions[get_column_letter(j)].width = min(width, 32)

    if table_name:
        ref = f"A{start_row}:{get_column_letter(len(frame.columns))}{last}"
        t = Table(displayName=table_name, ref=ref)
        t.tableStyleInfo = TableStyleInfo(name="TableStyleLight9",
                                          showRowStripes=True)
        ws.add_table(t)
    return last


def title(ws, text: str, sub: str = "") -> int:
    ws["A1"] = text
    ws["A1"].font = H1
    r = 2
    if sub:
        ws["A2"] = sub
        ws["A2"].font = MUTED
        r = 3
    ws.sheet_view.showGridLines = False
    return r + 1


# ===========================================================================
# 00 READ ME
# ===========================================================================
ws = wb.create_sheet("00 Read Me")
ws.sheet_view.showGridLines = False
ws["A1"] = "HR Analytics — Analysis Output"
ws["A1"].font = Font(name="Segoe UI", size=18, bold=True, color=NAVY)
ws["A2"] = "Workforce, attrition, compensation and promotion analysis"
ws["A2"].font = MUTED

readme = [
    ("", ""),
    ("SOURCE", ""),
    ("Dataset", "IBM HR Employee Attrition (public research dataset)"),
    ("Employees", f"{len(df):,}"),
    ("Columns analysed", f"{df.shape[1]} (35 original, 3 dropped as constant, 16 derived)"),
    ("Pipeline", "CSV → Python cleaning → MySQL → analysis → this workbook"),
    ("", ""),
    ("GRAIN", ""),
    ("One row =", "one employee. EmployeeNumber is unique and is the primary key."),
    ("", ""),
    ("KEY DEFINITIONS", ""),
    ("Attrition rate", "Leavers ÷ headcount. Equivalent to the mean of AttritionFlag (1/0)."),
    ("Company baseline", f"{BASE:.2f}% — the reference for every lift figure."),
    ("Lift", "Segment attrition ÷ baseline. 2.0× = leaves at twice the company rate."),
    ("Promotion overdue", "3+ years since last promotion (standard HR review trigger)."),
    ("Below level median", "Earns less than the median for their own job level."),
    ("", ""),
    ("HOW TO READ THIS", ""),
    ("Use lift, not counts", "The largest department always has the most leavers. "
                             "That is a headcount fact, not a risk signal."),
    ("Check the base size", "Any segment with n<30 is directional only and is flagged."),
    ("", ""),
    ("CAVEATS", ""),
    ("Point-in-time", "A single snapshot, not a time series. No hire/termination "
                      "dates exist, so 'hiring trend' cannot be computed."),
    ("Association ≠ cause", "Every figure is descriptive. Overtime is strongly "
                            "associated with attrition; this analysis cannot prove "
                            "it causes it."),
    ("Class imbalance", "Only 16% of rows are leavers — relevant to any future model."),
    ("Self-reported surveys", "Satisfaction scores are self-reported and were "
                              "captured at an unknown point relative to exit."),
]
r = 4
for k, v in readme:
    if k and not v:
        ws.cell(r, 1, k).font = H2
    elif k:
        ws.cell(r, 1, k).font = Font(name="Segoe UI", size=10, bold=True)
        c = ws.cell(r, 2, v)
        c.font, c.alignment = BODY, Alignment(wrap_text=True, vertical="top")
    r += 1
ws.column_dimensions["A"].width = 24
ws.column_dimensions["B"].width = 88

# ===========================================================================
# 01 SUMMARY
# ===========================================================================
ws = wb.create_sheet("01 Summary")
r = title(ws, "Executive Summary",
          f"IBM HR Employee Attrition  |  {len(df):,} employees  |  "
          f"baseline attrition {BASE:.2f}%")

summary = pd.DataFrame([
    ("Total employees", f"{facts['total_employees']:,}", "Workforce size"),
    ("Active employees", f"{facts['active_employees']:,}", "Currently employed"),
    ("Leavers", f"{facts['leavers']:,}", "Left the company"),
    ("Attrition rate", f"{facts['attrition_rate']}%", "THE headline HR metric"),
    ("Retention rate", f"{facts['retention_rate']}%", "Inverse of attrition"),
    ("Average salary", f"${facts['avg_salary']:,.0f}", "Monthly, all employees"),
    ("Median salary", f"${facts['median_salary']:,.0f}", "Below the mean — pay is right-skewed"),
    ("Total monthly payroll", f"${facts['total_monthly_payroll']:,}", "Monthly wage bill"),
    ("Average age", f"{facts['avg_age']} yrs", "Workforce age profile"),
    ("Average tenure", f"{facts['avg_years_at_company']} yrs", "Years at company"),
    ("Average experience", f"{facts['avg_total_experience']} yrs", "Total career"),
    ("Average job satisfaction", f"{facts['avg_job_satisfaction']} / 4", "Survey score"),
    ("Average work-life balance", f"{facts['avg_worklife_balance']} / 4", "Survey score"),
    ("Average performance", f"{facts['avg_performance_rating']} / 4", "Rating"),
    ("Departments", facts["departments"], "Business units"),
    ("Job roles", facts["job_roles"], "Distinct titles"),
    ("Gender split", f"{facts['pct_male']}% M / {facts['pct_female']}% F", "Workforce mix"),
    ("Working overtime", f"{facts['pct_overtime']}%", "STRONGEST attrition driver"),
    ("Promotion overdue", f"{facts['pct_promotion_overdue']}%", "3+ yrs without promotion"),
], columns=["Metric", "Value", "Note"])
r = write_df(ws, summary, r) + 2

ws.cell(r, 1, "TOP ATTRITION DRIVERS (by lift vs baseline)").font = H2
r += 1
drivers = pd.DataFrame([
    ("Overtime", facts["overtime_attrition"], facts["overtime_attrition"]/BASE,
     facts["overtime_headcount"]),
    ("Age 18-25", facts["worst_age_band"]["rate"], facts["worst_age_band"]["lift"],
     facts["worst_age_band"]["n"]),
    ("Tenure 0-1 yr", facts["first_year_attrition"], facts["first_year_attrition"]/BASE,
     facts["first_year_headcount"]),
    ("Job role: " + facts["worst_job_role"]["segment"], facts["worst_job_role"]["rate"],
     facts["worst_job_role"]["lift"], facts["worst_job_role"]["n"]),
    ("Travel: " + facts["worst_travel"]["segment"], facts["worst_travel"]["rate"],
     facts["worst_travel"]["lift"], facts["worst_travel"]["n"]),
    ("Marital: " + facts["worst_marital"]["segment"], facts["worst_marital"]["rate"],
     facts["worst_marital"]["lift"], facts["worst_marital"]["n"]),
    ("No stock options", facts["stock_option_0"]["rate"],
     facts["stock_option_0"]["rate"]/BASE, facts["stock_option_0"]["n"]),
    ("No training last year", facts["no_training"]["rate"],
     facts["no_training"]["rate"]/BASE, facts["no_training"]["n"]),
], columns=["Segment", "Attrition rate", "Lift vs baseline", "Headcount"])
drivers["Attrition rate"] = drivers["Attrition rate"].round(2)
drivers["Lift vs baseline"] = drivers["Lift vs baseline"].round(2)
drivers = drivers.sort_values("Lift vs baseline", ascending=False)
last = write_df(ws, drivers, r, pct_cols=("Attrition rate",))
ws.conditional_formatting.add(
    f"C{r+1}:C{last}",
    ColorScaleRule(start_type="min", start_color="FFFFFF",
                   end_type="max", end_color=RED))

# ===========================================================================
# 02 CLEANED DATA
# ===========================================================================
ws = wb.create_sheet("02 Cleaned Data")
write_df(ws, df, 1)
ws.freeze_panes = "A2"
ws.auto_filter.ref = f"A1:{get_column_letter(df.shape[1])}{len(df)+1}"

# ===========================================================================
# 03 DEPARTMENT
# ===========================================================================
ws = wb.create_sheet("03 Department")
r = title(ws, "Department Scorecard",
          "Sorted by attrition rate. Lift = department rate ÷ company baseline.")
dept = pd.read_excel(REPORTS / "analysis_tables.xlsx", sheet_name="department_scorecard")
last = write_df(ws, dept, r, pct_cols=("attrition_rate", "pct_overtime",
                                       "pct_promo_overdue"),
                money_cols=("avg_income",))
col = get_column_letter(list(dept.columns).index("attrition_rate") + 1)
ws.conditional_formatting.add(
    f"{col}{r+1}:{col}{last}",
    CellIsRule(operator="greaterThan", formula=[str(BASE)],
               fill=PatternFill("solid", fgColor="F8D7DA")))

# ===========================================================================
# 04 ATTRITION
# ===========================================================================
ws = wb.create_sheet("04 Attrition")
r = title(ws, "Attrition Analysis",
          f"Every dimension ranked by attrition rate. Baseline = {BASE:.2f}%. "
          "Segments with n<30 are flagged as directional.")
xl = pd.ExcelFile(REPORTS / "analysis_tables.xlsx")
for sheet, label in [("overtime", "By Overtime"), ("age_band", "By Age Band"),
                     ("tenure_band", "By Tenure"), ("job_role", "By Job Role"),
                     ("job_satisfaction", "By Job Satisfaction"),
                     ("worklife_balance", "By Work-Life Balance"),
                     ("business_travel", "By Business Travel"),
                     ("marital_status", "By Marital Status"),
                     ("gender", "By Gender"), ("salary_slab", "By Salary Band")]:
    ws.cell(r, 1, label).font = H2
    r += 1
    t = xl.parse(sheet)
    keep = [c for c in t.columns if c in (
        t.columns[0], "headcount", "leavers", "attrition_rate",
        "lift_vs_baseline", "pct_of_leavers", "small_base")]
    last = write_df(ws, t[keep], r, pct_cols=("attrition_rate", "pct_of_leavers"))
    c_ = get_column_letter(keep.index("attrition_rate") + 1)
    ws.conditional_formatting.add(
        f"{c_}{r+1}:{c_}{last}",
        CellIsRule(operator="greaterThan", formula=[str(BASE)],
                   fill=PatternFill("solid", fgColor="F8D7DA")))
    r = last + 2

# ===========================================================================
# 05 SALARY
# ===========================================================================
ws = wb.create_sheet("05 Salary")
r = title(ws, "Compensation Analysis",
          "Pay is compared WITHIN job level. A raw leaver-vs-stayer comparison "
          "is misleading because leavers skew junior.")
ws.cell(r, 1, "By Department").font = H2
r = write_df(ws, xl.parse("department_salary"), r + 1,
             pct_cols=("attrition_rate",),
             money_cols=("avg_income", "median_income", "min_income",
                         "max_income", "total_payroll")) + 2

ws.cell(r, 1, "Median Income: Leavers vs Stayers, WITHIN Job Level").font = H2
r += 1
ws.cell(r, 1, "A negative gap means leavers were paid less than stayers at the "
              "same level — the fair comparison.").font = MUTED
r = write_df(ws, xl.parse("pay_gap_by_level"), r + 1,
             money_cols=("No", "Yes"), pct_cols=("gap_pct",)) + 2

ws.cell(r, 1, "By Salary Band").font = H2
r = write_df(ws, xl.parse("salary_slab"), r + 1,
             pct_cols=("attrition_rate", "pct_of_leavers"),
             money_cols=("avg_income",)) + 2

ws.cell(r, 1, "Pay Position vs Own Job Level").font = H2
r += 1
paypos = pd.DataFrame([
    ("Below their level median", facts["below_level_median_attrition"],
     int(df.BelowLevelMedian.sum())),
    ("At or above their level median", facts["at_or_above_level_median_attrition"],
     int((1 - df.BelowLevelMedian).sum())),
], columns=["Pay position", "Attrition rate", "Headcount"])
write_df(ws, paypos, r, pct_cols=("Attrition rate",))

# ===========================================================================
# 06 PROMOTION
# ===========================================================================
ws = wb.create_sheet("06 Promotion")
r = title(ws, "Promotion Analysis",
          "Includes the Simpson's paradox correction — the raw finding reverses "
          "once tenure is controlled.")

ws.cell(r, 1, "⚠ METHODOLOGICAL WARNING").font = Font(
    name="Segoe UI", size=11, bold=True, color=RED)
r += 1
for line in [
    f"Raw comparison: promotion-overdue employees leave LESS "
    f"({facts['overdue_attrition']}%) than recently-promoted ones "
    f"({facts['recent_promo_attrition']}%). This is a CONFOUND, not a finding.",
    "'Overdue' requires 3+ years since promotion, so the group structurally "
    "cannot contain a first-year hire — and first-year hires leave at 34.88%.",
    f"Controlled for tenure (5+ years only), the direction REVERSES: overdue "
    f"{facts['overdue_attrition_5yr']}% vs not-overdue "
    f"{facts['not_overdue_attrition_5yr']}% — a "
    f"{facts['overdue_lift_controlled']}× risk.",
    "Acting on the raw number would have told HR to de-prioritise promotions. "
    "That would have been the wrong call.",
]:
    c = ws.cell(r, 1, line)
    c.font = BODY
    c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=8)
    ws.row_dimensions[r].height = 30
    r += 1
r += 1

ws.cell(r, 1, "Attrition by Promotion Status, WITHIN Tenure Band").font = H2
r = write_df(ws, xl.parse("promotion_tenure_controlled"), r + 1,
             pct_cols=("not_overdue_rate", "overdue_rate")) + 2

ws.cell(r, 1, "Attrition by Years Since Last Promotion").font = H2
r = write_df(ws, xl.parse("promotion_years"), r + 1,
             pct_cols=("attrition_rate",)) + 2

# ===========================================================================
# 07 RETENTION LIST - the sheet HR actually acts on
# ===========================================================================
ws = wb.create_sheet("07 Retention List")
r = title(ws, "Retention Watch List",
          "Active employees carrying 3+ attrition risk factors, ranked by risk "
          "score. This is the operational output: named people, not percentages.")

active = df[df.AttritionFlag == 0].copy()
# Risk score = count of evidence-based risk factors, each independently
# validated in the EDA as carrying above-baseline attrition.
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
    + active.BelowLevelMedian
)
watch = (active[active.RiskScore >= 5]
         .sort_values(["RiskScore", "MonthlyIncome"], ascending=[False, False])
         [["EmployeeNumber", "Department", "JobRole", "JobLevel", "Age",
           "MonthlyIncome", "YearsAtCompany", "YearsSinceLastPromotion",
           "OverTime", "JobSatisfaction", "WorkLifeBalance",
           "StockOptionLevel", "RiskScore"]])
ws.cell(r, 1, f"{len(watch)} active employees carry 5+ risk factors "
              f"({100*len(watch)/len(active):.1f}% of the active workforce). "
              f"Sorted by risk score, then by salary — a high earner leaving "
              f"costs more to replace.").font = MUTED
r += 2
last = write_df(ws, watch, r, money_cols=("MonthlyIncome",),
                table_name="RetentionWatchList")
rc = get_column_letter(list(watch.columns).index("RiskScore") + 1)
ws.conditional_formatting.add(
    f"{rc}{r+1}:{rc}{last}",
    ColorScaleRule(start_type="min", start_color="FFF3CD",
                   end_type="max", end_color=RED))
ws.freeze_panes = f"A{r+1}"

wb.save(OUT)
print(f"[saved] {OUT}")
print(f"[sheets] {', '.join(wb.sheetnames)}")
print(f"[watch list] {len(watch)} employees flagged with 5+ risk factors")
