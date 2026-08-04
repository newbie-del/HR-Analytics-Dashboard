"""
HR ANALYTICS  |  03 - VISUALISATION
===================================

Step 7: generate every chart with **Matplotlib only** (no Seaborn, per spec).

INPUT   Dataset/HR Employee Data - Cleaned.csv
OUTPUT  Images/*.png  (12 charts, 150 dpi)

CHART DESIGN RULES applied throughout
-------------------------------------
1. Every attrition chart carries the 16.12% company baseline as a reference
   line. A bar showing "20%" means nothing until the reader knows the average.
2. Base sizes (n=) are printed on segment charts. A 60% attrition rate on
   n=8 is noise, and hiding the denominator is how dashboards mislead.
3. No chartjunk: no 3-D, no shadows, no gradients, no redundant legends.
4. Colour is used for meaning, not decoration - one accent colour for "risk",
   one neutral for everything else. Red is never the sole signal carrier;
   the ordering and the baseline line carry it too.
5. Direct labelling over legends wherever a legend would be a lookup task.

Run: python Python/03_visualization.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")                     # headless: no display needed
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter, PercentFormatter

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "Dataset" / "HR Employee Data - Cleaned.csv"
IMG = ROOT / "Images"
IMG.mkdir(exist_ok=True)

# ---- Corporate palette ----------------------------------------------------
NAVY = "#1F3A5F"      # primary
TEAL = "#2E8B8B"      # secondary
AMBER = "#E8A33D"     # attention
RED = "#C4453C"       # risk
GREY = "#8A94A0"      # neutral / context
LIGHT = "#E8ECF1"     # gridlines, fills
TEXT = "#1C2833"

plt.rcParams.update({
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "axes.edgecolor": LIGHT,
    "axes.labelcolor": TEXT,
    "axes.titlecolor": TEXT,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "axes.grid": True,
    "grid.color": LIGHT,
    "grid.linewidth": 0.8,
    "axes.axisbelow": True,
    "xtick.color": TEXT,
    "ytick.color": TEXT,
    "font.family": "sans-serif",
    "font.sans-serif": ["Segoe UI", "DejaVu Sans", "Arial"],
    "font.size": 9.5,
    "figure.dpi": 150,
    "savefig.dpi": 150,
    "savefig.bbox": "tight",
    "legend.frameon": False,
})

df = pd.read_csv(CLEAN)
BASE = 100 * df.AttritionFlag.mean()
saved: list[str] = []


def finish(fig, name: str, source: str = "") -> None:
    """Add a source note, save, close."""
    fig.text(0.01, -0.01,
             source or f"IBM HR Employee Attrition  |  n = {len(df):,} employees",
             fontsize=7.5, color=GREY, ha="left")
    path = IMG / name
    fig.savefig(path)
    plt.close(fig)
    saved.append(name)
    print(f"  [saved] {name}")


def despine(ax, keep=("left", "bottom")) -> None:
    for side in ["top", "right", "left", "bottom"]:
        ax.spines[side].set_visible(side in keep)


def baseline(ax, horizontal: bool = False) -> None:
    """Draw the company attrition baseline - context for every rate chart."""
    fn = ax.axvline if horizontal else ax.axhline
    fn(BASE, color=RED, linestyle="--", linewidth=1.3, zorder=5,
       label=f"Company baseline {BASE:.1f}%")
    ax.legend(loc="best", fontsize=8.5)


def rate_by(col: str) -> pd.DataFrame:
    g = df.groupby(col, observed=True).agg(
        n=("EmployeeNumber", "count"),
        rate=("AttritionFlag", "mean")).reset_index()
    g["rate"] = 100 * g["rate"]
    return g


# ===========================================================================
# 1. Attrition overview - the headline
# ===========================================================================
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2),
                               gridspec_kw={"width_ratios": [1, 1.6]})

counts = df.Attrition.value_counts()
w, _, at = ax1.pie(counts.values, labels=["Stayed", "Left"],
                   colors=[TEAL, RED], autopct="%1.1f%%", startangle=90,
                   wedgeprops=dict(width=0.42, edgecolor="white", linewidth=2),
                   textprops=dict(fontsize=10.5))
for t in at:
    t.set_color("white"); t.set_fontweight("bold")
ax1.set_title("Overall Attrition", pad=14)
ax1.text(0, 0, f"{counts['Yes']}\nleavers", ha="center", va="center",
         fontsize=11, fontweight="bold", color=TEXT)

d = rate_by("Department").sort_values("rate")
bars = ax2.barh(d.Department, d.rate,
                color=[RED if r > BASE else TEAL for r in d.rate], height=0.55)
for b, (_, r) in zip(bars, d.iterrows()):
    ax2.text(b.get_width() + 0.4, b.get_y() + b.get_height()/2,
             f"{r.rate:.1f}%  (n={r.n})", va="center", fontsize=9, color=TEXT)
ax2.set_title("Attrition Rate by Department", pad=14)
ax2.set_xlabel("Attrition rate")
ax2.xaxis.set_major_formatter(PercentFormatter())
ax2.set_xlim(0, max(d.rate) * 1.38)
baseline(ax2, horizontal=True)
despine(ax2)
ax2.grid(axis="y", visible=False)
fig.tight_layout()
finish(fig, "01_attrition_overview.png")


# ===========================================================================
# 2. Overtime - the strongest single lever
# ===========================================================================
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))

o = rate_by("OverTime")
b = ax1.bar(o.OverTime, o.rate, color=[TEAL, RED], width=0.5)
for bb, (_, r) in zip(b, o.iterrows()):
    ax1.text(bb.get_x() + bb.get_width()/2, bb.get_height() + 0.7,
             f"{r.rate:.1f}%\n(n={r.n})", ha="center", fontsize=9.5,
             fontweight="bold", color=TEXT)
mult = o[o.OverTime == "Yes"].rate.iloc[0] / o[o.OverTime == "No"].rate.iloc[0]
ax1.set_title(f"Overtime drives {mult:.1f}x higher attrition", pad=14)
ax1.set_ylabel("Attrition rate")
ax1.yaxis.set_major_formatter(PercentFormatter())
ax1.set_ylim(0, max(o.rate) * 1.32)
ax1.set_xlabel("Works overtime")
despine(ax1); ax1.grid(axis="x", visible=False)

# The compounding effect: overtime x job satisfaction
piv = df.pivot_table(index="JobSatisfactionLabel", columns="OverTime",
                     values="AttritionFlag", aggfunc="mean") * 100
x = np.arange(len(piv))
ax2.bar(x - 0.2, piv["No"], 0.4, label="No overtime", color=TEAL)
ax2.bar(x + 0.2, piv["Yes"], 0.4, label="Overtime", color=RED)
for i, (nv, yv) in enumerate(zip(piv["No"], piv["Yes"])):
    ax2.text(i - 0.2, nv + 0.8, f"{nv:.0f}", ha="center", fontsize=8.5, color=TEXT)
    ax2.text(i + 0.2, yv + 0.8, f"{yv:.0f}", ha="center", fontsize=8.5,
             color=TEXT, fontweight="bold")
ax2.set_xticks(x)
ax2.set_xticklabels([s.split(" ", 1)[1] for s in piv.index], fontsize=9)
ax2.set_title("Overtime × Job Satisfaction (compounding)", pad=14)
ax2.set_ylabel("Attrition rate")
ax2.yaxis.set_major_formatter(PercentFormatter())
ax2.set_xlabel("Job satisfaction")
ax2.legend(fontsize=8.5)
ax2.set_ylim(0, max(piv["Yes"]) * 1.25)
despine(ax2); ax2.grid(axis="x", visible=False)
fig.tight_layout()
finish(fig, "02_overtime_impact.png")


# ===========================================================================
# 3. Age & tenure - when do people leave?
# ===========================================================================
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))

a = rate_by("AgeBand")
bars = ax1.bar(a.AgeBand.astype(str), a.rate,
               color=[RED if r > BASE else TEAL for r in a.rate], width=0.6)
for bb, (_, r) in zip(bars, a.iterrows()):
    ax1.text(bb.get_x() + bb.get_width()/2, bb.get_height() + 0.6,
             f"{r.rate:.1f}%\nn={r.n}", ha="center", fontsize=8.5, color=TEXT)
ax1.set_title("Attrition by Age Band", pad=14)
ax1.set_ylabel("Attrition rate"); ax1.set_xlabel("Age band")
ax1.yaxis.set_major_formatter(PercentFormatter())
ax1.set_ylim(0, max(a.rate) * 1.3)
baseline(ax1); despine(ax1); ax1.grid(axis="x", visible=False)

# Tenure curve - the first-year cliff
t = df.groupby("YearsAtCompany").agg(
    n=("EmployeeNumber", "count"), rate=("AttritionFlag", "mean")).reset_index()
t["rate"] *= 100
t = t[t.n >= 10]                       # suppress noisy tail
ax2.plot(t.YearsAtCompany, t.rate, marker="o", color=NAVY, linewidth=2,
         markersize=5, markerfacecolor="white", markeredgewidth=1.6)
ax2.fill_between(t.YearsAtCompany, t.rate, alpha=0.12, color=NAVY)
ax2.axhline(BASE, color=RED, linestyle="--", linewidth=1.3,
            label=f"Baseline {BASE:.1f}%")
ax2.annotate(f"First-year cliff\n{t.iloc[0].rate:.0f}% at year 0",
             xy=(t.iloc[0].YearsAtCompany, t.iloc[0].rate),
             xytext=(6, t.iloc[0].rate - 5), fontsize=8.5, color=RED,
             arrowprops=dict(arrowstyle="->", color=RED, lw=1.2))
ax2.set_title("Attrition by Tenure (segments with n≥10)", pad=14)
ax2.set_xlabel("Years at company"); ax2.set_ylabel("Attrition rate")
ax2.yaxis.set_major_formatter(PercentFormatter())
ax2.legend(fontsize=8.5); despine(ax2); ax2.grid(axis="x", visible=False)
fig.tight_layout()
finish(fig, "03_age_tenure_attrition.png")


# ===========================================================================
# 4. Salary distribution
# ===========================================================================
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))

ax1.hist(df.MonthlyIncome, bins=40, color=NAVY, alpha=0.85, edgecolor="white")
ax1.axvline(df.MonthlyIncome.median(), color=AMBER, linewidth=2,
            label=f"Median ${df.MonthlyIncome.median():,.0f}")
ax1.axvline(df.MonthlyIncome.mean(), color=RED, linestyle="--", linewidth=2,
            label=f"Mean ${df.MonthlyIncome.mean():,.0f}")
ax1.set_title("Monthly Income Distribution", pad=14)
ax1.set_xlabel("Monthly income (USD)"); ax1.set_ylabel("Employees")
ax1.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v/1000:.0f}K"))
ax1.legend(fontsize=8.5); despine(ax1); ax1.grid(axis="x", visible=False)
ax1.text(0.97, 0.72, "Right-skewed:\nmean > median", transform=ax1.transAxes,
         ha="right", fontsize=8.5, color=GREY, style="italic")

s = rate_by("SalarySlab")
bars = ax2.bar(s.SalarySlab.astype(str), s.rate,
               color=[RED if r > BASE else TEAL for r in s.rate], width=0.6)
for bb, (_, r) in zip(bars, s.iterrows()):
    ax2.text(bb.get_x() + bb.get_width()/2, bb.get_height() + 0.6,
             f"{r.rate:.1f}%\nn={r.n}", ha="center", fontsize=8.5, color=TEXT)
ax2.set_title("Attrition by Salary Band", pad=14)
ax2.set_xlabel("Monthly income band"); ax2.set_ylabel("Attrition rate")
ax2.yaxis.set_major_formatter(PercentFormatter())
ax2.set_ylim(0, max(s.rate) * 1.3)
baseline(ax2); despine(ax2); ax2.grid(axis="x", visible=False)
fig.tight_layout()
finish(fig, "04_salary_analysis.png")


# ===========================================================================
# 5. Job role - where the risk concentrates
# ===========================================================================
fig, ax = plt.subplots(figsize=(10, 5.2))
r = rate_by("JobRole").sort_values("rate")
bars = ax.barh(r.JobRole, r.rate,
               color=[RED if v > BASE else TEAL for v in r.rate], height=0.62)
for b, (_, row) in zip(bars, r.iterrows()):
    ax.text(b.get_width() + 0.5, b.get_y() + b.get_height()/2,
            f"{row.rate:.1f}%   n={row.n}", va="center", fontsize=8.8, color=TEXT)
ax.set_title("Attrition Rate by Job Role", pad=14)
ax.set_xlabel("Attrition rate")
ax.xaxis.set_major_formatter(PercentFormatter())
ax.set_xlim(0, max(r.rate) * 1.32)
baseline(ax, horizontal=True); despine(ax); ax.grid(axis="y", visible=False)
fig.tight_layout()
finish(fig, "05_jobrole_attrition.png")


# ===========================================================================
# 6. Satisfaction drivers
# ===========================================================================
fig, axes = plt.subplots(1, 3, figsize=(13, 4))
for ax, (col, title) in zip(axes, [
        ("JobSatisfactionLabel", "Job Satisfaction"),
        ("EnvironmentSatisfactionLabel", "Environment Satisfaction"),
        ("WorkLifeBalanceLabel", "Work-Life Balance")]):
    g = rate_by(col)
    bars = ax.bar(range(len(g)), g.rate,
                  color=[RED if v > BASE else TEAL for v in g.rate], width=0.62)
    for i, (bb, (_, row)) in enumerate(zip(bars, g.iterrows())):
        ax.text(i, bb.get_height() + 0.5, f"{row.rate:.0f}%\nn={row.n}",
                ha="center", fontsize=8.2, color=TEXT)
    ax.set_xticks(range(len(g)))
    ax.set_xticklabels([s.split(" ", 1)[1] for s in g.iloc[:, 0]],
                       fontsize=8.5, rotation=15)
    ax.axhline(BASE, color=RED, linestyle="--", linewidth=1.1)
    ax.set_title(title, pad=12)
    ax.set_ylim(0, max(g.rate) * 1.32)
    ax.yaxis.set_major_formatter(PercentFormatter())
    despine(ax); ax.grid(axis="x", visible=False)
axes[0].set_ylabel("Attrition rate")
fig.suptitle(f"Satisfaction Drivers  (dashed line = {BASE:.1f}% company baseline)",
             fontsize=12.5, fontweight="bold", y=1.02)
fig.tight_layout()
finish(fig, "06_satisfaction_drivers.png")


# ===========================================================================
# 7. Promotion - including the Simpson's paradox reversal
# ===========================================================================
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.4))

p = df.groupby("YearsSinceLastPromotion").agg(
    n=("EmployeeNumber", "count"), rate=("AttritionFlag", "mean")).reset_index()
p["rate"] *= 100
p = p[p.n >= 15]
ax1.plot(p.YearsSinceLastPromotion, p.rate, marker="o", color=NAVY,
         linewidth=2, markersize=5, markerfacecolor="white", markeredgewidth=1.5)
ax1.axhline(BASE, color=RED, linestyle="--", linewidth=1.2,
            label=f"Baseline {BASE:.1f}%")
ax1.set_title("Attrition by Years Since Promotion", pad=14)
ax1.set_xlabel("Years since last promotion"); ax1.set_ylabel("Attrition rate")
ax1.yaxis.set_major_formatter(PercentFormatter())
ax1.legend(fontsize=8.5); despine(ax1); ax1.grid(axis="x", visible=False)

# The reversal, shown explicitly
raw_o = 100 * df[df.PromotionOverdue == 1].AttritionFlag.mean()
raw_n = 100 * df[df.PromotionOverdue == 0].AttritionFlag.mean()
ctl = df[df.YearsAtCompany >= 5]
c_o = 100 * ctl[ctl.PromotionOverdue == 1].AttritionFlag.mean()
c_n = 100 * ctl[ctl.PromotionOverdue == 0].AttritionFlag.mean()

x = np.arange(2)
ax2.bar(x - 0.2, [raw_n, c_n], 0.4, label="Promoted recently", color=TEAL)
ax2.bar(x + 0.2, [raw_o, c_o], 0.4, label="Promotion overdue (3+ yrs)", color=RED)
for i, (nv, ov) in enumerate([(raw_n, raw_o), (c_n, c_o)]):
    ax2.text(i - 0.2, nv + 0.4, f"{nv:.1f}%", ha="center", fontsize=9, color=TEXT)
    ax2.text(i + 0.2, ov + 0.4, f"{ov:.1f}%", ha="center", fontsize=9,
             fontweight="bold", color=TEXT)
ax2.set_xticks(x)
ax2.set_xticklabels(["ALL employees\n(confounded)",
                     "Tenure 5+ yrs only\n(controlled)"], fontsize=9)
ax2.set_title("Simpson's Paradox: the finding reverses", pad=14)
ax2.set_ylabel("Attrition rate")
ax2.yaxis.set_major_formatter(PercentFormatter())
ax2.set_ylim(0, max(raw_n, raw_o, c_n, c_o) * 1.42)
ax2.legend(fontsize=8.3, loc="upper right")
ax2.annotate("", xy=(1.2, c_o + 1.4), xytext=(0.2, raw_o + 1.4),
             arrowprops=dict(arrowstyle="->", color=GREY, lw=1.2,
                             connectionstyle="arc3,rad=-0.25"))
ax2.text(0.7, max(raw_n, raw_o) * 1.26,
         "Overdue group cannot contain\nfirst-year hires (34.9% attrition)",
         ha="center", fontsize=7.8, color=GREY, style="italic")
despine(ax2); ax2.grid(axis="x", visible=False)
fig.tight_layout()
finish(fig, "07_promotion_analysis.png")


# ===========================================================================
# 8. Education & business travel
# ===========================================================================
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.3))

e = rate_by("EducationField").sort_values("rate")
bars = ax1.barh(e.EducationField, e.rate,
                color=[RED if v > BASE else TEAL for v in e.rate], height=0.6)
for b, (_, row) in zip(bars, e.iterrows()):
    flag = " *" if row.n < 30 else ""
    ax1.text(b.get_width() + 0.4, b.get_y() + b.get_height()/2,
             f"{row.rate:.1f}%  n={row.n}{flag}", va="center", fontsize=8.5,
             color=GREY if row.n < 30 else TEXT)
ax1.set_title("Attrition by Education Field", pad=14)
ax1.set_xlabel("Attrition rate")
ax1.xaxis.set_major_formatter(PercentFormatter())
ax1.set_xlim(0, max(e.rate) * 1.42)
ax1.axvline(BASE, color=RED, linestyle="--", linewidth=1.2)
ax1.text(0.98, 0.03, "* n<30, directional only", transform=ax1.transAxes,
         ha="right", fontsize=7.5, color=GREY, style="italic")
despine(ax1); ax1.grid(axis="y", visible=False)

b_ = rate_by("BusinessTravel").sort_values("rate")
bars = ax2.bar(b_.BusinessTravel, b_.rate,
               color=[RED if v > BASE else TEAL for v in b_.rate], width=0.55)
for bb, (_, row) in zip(bars, b_.iterrows()):
    ax2.text(bb.get_x() + bb.get_width()/2, bb.get_height() + 0.5,
             f"{row.rate:.1f}%\nn={row.n}", ha="center", fontsize=8.8, color=TEXT)
ax2.set_title("Attrition by Business Travel", pad=14)
ax2.set_ylabel("Attrition rate")
ax2.yaxis.set_major_formatter(PercentFormatter())
ax2.set_ylim(0, max(b_.rate) * 1.3)
ax2.axhline(BASE, color=RED, linestyle="--", linewidth=1.2,
            label=f"Baseline {BASE:.1f}%")
ax2.legend(fontsize=8.5); despine(ax2); ax2.grid(axis="x", visible=False)
fig.tight_layout()
finish(fig, "08_education_travel.png")


# ===========================================================================
# 9. Correlation heatmap - built with imshow, no Seaborn
# ===========================================================================
key = ["AttritionFlag", "Age", "MonthlyIncome", "JobLevel", "TotalWorkingYears",
       "YearsAtCompany", "YearsInCurrentRole", "YearsSinceLastPromotion",
       "YearsWithCurrManager", "JobSatisfaction", "EnvironmentSatisfaction",
       "WorkLifeBalance", "JobInvolvement", "OverTimeFlag", "DistanceFromHome",
       "StockOptionLevel", "TrainingTimesLastYear", "NumCompaniesWorked"]
cm = df[key].corr()

fig, ax = plt.subplots(figsize=(10.5, 8.5))
im = ax.imshow(cm, cmap="RdBu_r", vmin=-1, vmax=1)
ax.set_xticks(range(len(key)))
ax.set_yticks(range(len(key)))
ax.set_xticklabels(key, rotation=45, ha="right", fontsize=8)
ax.set_yticklabels(key, fontsize=8)
for i in range(len(key)):
    for j in range(len(key)):
        v = cm.iloc[i, j]
        if abs(v) >= 0.25:              # label only meaningful cells
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=7,
                    color="white" if abs(v) > 0.6 else TEXT,
                    fontweight="bold" if abs(v) > 0.5 else "normal")
ax.set_title("Correlation Matrix — Key HR Variables", pad=16, fontsize=13)
fig.colorbar(im, ax=ax, shrink=0.72, label="Pearson r")
ax.grid(False)
fig.text(0.5, -0.02,
         "Cells labelled where |r| ≥ 0.25. Correlations with the binary "
         "attrition target are small by construction and rank drivers "
         "rather than measure effect size.",
         ha="center", fontsize=7.5, color=GREY)
fig.tight_layout()
finish(fig, "09_correlation_matrix.png")


# ===========================================================================
# 10. Department headcount & payroll
# ===========================================================================
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))

d2 = df.groupby("Department").agg(
    n=("EmployeeNumber", "count"), payroll=("MonthlyIncome", "sum"),
    avg=("MonthlyIncome", "mean")).reset_index().sort_values("n")
bars = ax1.barh(d2.Department, d2.n, color=NAVY, height=0.55)
for b, (_, r) in zip(bars, d2.iterrows()):
    ax1.text(b.get_width() + 12, b.get_y() + b.get_height()/2,
             f"{r.n}  ({100*r.n/len(df):.0f}%)", va="center", fontsize=9, color=TEXT)
ax1.set_title("Headcount by Department", pad=14)
ax1.set_xlabel("Employees"); ax1.set_xlim(0, d2.n.max()*1.25)
despine(ax1); ax1.grid(axis="y", visible=False)

bars = ax2.barh(d2.Department, d2.avg, color=TEAL, height=0.55)
for b, (_, r) in zip(bars, d2.iterrows()):
    ax2.text(b.get_width() + 80, b.get_y() + b.get_height()/2,
             f"${r.avg:,.0f}", va="center", fontsize=9, color=TEXT)
ax2.set_title("Average Monthly Income by Department", pad=14)
ax2.set_xlabel("Average monthly income (USD)")
ax2.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v/1000:.0f}K"))
ax2.set_xlim(0, d2.avg.max()*1.25)
despine(ax2); ax2.grid(axis="y", visible=False)
fig.tight_layout()
finish(fig, "10_department_overview.png")


# ===========================================================================
# 11. Performance & training
# ===========================================================================
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))

pr = rate_by("PerformanceRatingLabel")
bars = ax1.bar([s.split(" ", 1)[1] for s in pr.iloc[:, 0]], pr.rate,
               color=[RED if v > BASE else TEAL for v in pr.rate], width=0.5)
for bb, (_, r) in zip(bars, pr.iterrows()):
    ax1.text(bb.get_x()+bb.get_width()/2, bb.get_height()+0.4,
             f"{r.rate:.1f}%\nn={r.n}", ha="center", fontsize=9, color=TEXT)
ax1.set_title("Attrition by Performance Rating", pad=14)
ax1.set_ylabel("Attrition rate"); ax1.set_xlabel("Performance rating")
ax1.yaxis.set_major_formatter(PercentFormatter())
ax1.set_ylim(0, max(pr.rate)*1.3)
ax1.axhline(BASE, color=RED, linestyle="--", linewidth=1.2)
ax1.text(0.5, 0.9, "Virtually identical — performance\ndoes NOT predict who leaves",
         transform=ax1.transAxes, ha="center", fontsize=8.5, color=GREY,
         style="italic")
despine(ax1); ax1.grid(axis="x", visible=False)

tr = rate_by("TrainingTimesLastYear")
bars = ax2.bar(tr.TrainingTimesLastYear.astype(str), tr.rate,
               color=[RED if v > BASE else TEAL for v in tr.rate], width=0.6)
for bb, (_, r) in zip(bars, tr.iterrows()):
    ax2.text(bb.get_x()+bb.get_width()/2, bb.get_height()+0.4,
             f"{r.rate:.0f}%\nn={r.n}", ha="center", fontsize=8, color=TEXT)
ax2.set_title("Attrition by Training Sessions Last Year", pad=14)
ax2.set_ylabel("Attrition rate"); ax2.set_xlabel("Training sessions")
ax2.yaxis.set_major_formatter(PercentFormatter())
ax2.set_ylim(0, max(tr.rate)*1.3)
ax2.axhline(BASE, color=RED, linestyle="--", linewidth=1.2,
            label=f"Baseline {BASE:.1f}%")
ax2.legend(fontsize=8.5); despine(ax2); ax2.grid(axis="x", visible=False)
fig.tight_layout()
finish(fig, "11_performance_training.png")


# ===========================================================================
# 12. Attrition driver ranking - the executive summary chart
# ===========================================================================
segments = [
    ("Overtime", df.OverTimeFlag == 1),
    ("Job satisfaction = Low", df.JobSatisfaction == 1),
    ("Tenure 0-1 yr", df.YearsAtCompany <= 1),
    ("Age 18-25", df.Age <= 25),
    ("Single", df.MaritalStatus == "Single"),
    ("Travel frequently", df.BusinessTravel == "Travel Frequently"),
    ("No stock options", df.StockOptionLevel == 0),
    ("Salary < $3K", df.MonthlyIncome < 3000),
    ("Job level 1", df.JobLevel == 1),
    ("Work-life balance = Bad", df.WorkLifeBalance == 1),
    ("Environment satis. = Low", df.EnvironmentSatisfaction == 1),
    ("No training last year", df.TrainingTimesLastYear == 0),
    ("Commute 20+ miles", df.DistanceFromHome > 20),
    # Protective segments included deliberately. A chart showing only
    # high-risk groups implies everything is a risk and gives a manager no
    # sense of what "good" looks like - the contrast is the useful part.
    ("Tenure 10+ yrs", df.YearsAtCompany >= 10),
    ("Job level 4-5 (senior)", df.JobLevel >= 4),
    ("Salary $10K+", df.MonthlyIncome >= 10000),
    ("Stock options level 1+", df.StockOptionLevel >= 1),
]
rows = []
for label, mask in segments:
    sub = df[mask]
    rows.append({"segment": label, "n": len(sub),
                 "rate": 100*sub.AttritionFlag.mean(),
                 "lift": (100*sub.AttritionFlag.mean())/BASE})
rank = pd.DataFrame(rows).sort_values("lift")

fig, ax = plt.subplots(figsize=(10, 7))
colors = [RED if l >= 1.5 else (AMBER if l >= 1.2 else TEAL) for l in rank.lift]
bars = ax.barh(rank.segment, rank.lift, color=colors, height=0.62)
for b, (_, r) in zip(bars, rank.iterrows()):
    ax.text(b.get_width()+0.03, b.get_y()+b.get_height()/2,
            f"{r.lift:.2f}×   {r.rate:.0f}%   n={r.n}", va="center",
            fontsize=8.8, color=TEXT)
ax.axvline(1.0, color=TEXT, linewidth=1.4, label="Company baseline (1.0×)")
ax.set_title("Attrition Risk Multiplier by Segment", pad=16, fontsize=13.5)
ax.set_xlabel("Attrition lift vs company baseline (16.12%)")
ax.set_xlim(0, rank.lift.max()*1.32)
handles = [
    plt.Rectangle((0, 0), 1, 1, color=RED),
    plt.Rectangle((0, 0), 1, 1, color=AMBER),
    plt.Rectangle((0, 0), 1, 1, color=TEAL),
]
ax.legend(handles + [plt.Line2D([0], [0], color=TEXT, linewidth=1.4)],
          ["High risk (≥1.5×)", "Elevated (1.2–1.5×)", "At or below baseline",
           "Baseline (1.0×)"],
          fontsize=8.3, loc="lower right")
despine(ax); ax.grid(axis="y", visible=False)
fig.text(0.01, -0.03,
         "Lift = segment attrition ÷ 16.12% baseline. Segments overlap "
         "(an employee can appear in several) and lift is descriptive, "
         "not a controlled effect estimate.",
         fontsize=7.5, color=GREY, ha="left")
fig.tight_layout()
finish(fig, "12_attrition_driver_ranking.png")


print(f"\n[done] {len(saved)} charts saved to Images/")
