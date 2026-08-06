"""
HR ANALYTICS  |  05 - EXECUTIVE EXCEL DASHBOARD
===============================================

Step 9: build `Excel Dashboard/HR Dashboard.xlsx` via Excel COM so the file
contains REAL Excel objects rather than pictures of them:

  - one PivotCache over the cleaned data (shared, so the file stays small)
  - 11 PivotTables
  - 10 native PivotCharts bound to those pivots
  - 7 slicers, each connected to EVERY pivot, so one click refilters everything
  - 6 KPI cards built from merged cells holding LIVE formulas

Why COM and not openpyxl: openpyxl cannot create PivotTables or slicers. A
dashboard whose "slicers" are static images is the fastest way to lose
credibility in an interview.

THREE COM GOTCHAS handled here (each cost real debugging time):
  1. Slicers.Add must use NAMED arguments with `Level` omitted entirely.
     Passing Level="" positionally throws 0x800A03EC on a table-based cache.
  2. PivotField.AutoShow throws on high-cardinality fields; PivotFilters.Add2
     is the reliable API for Top-N.
  3. The mso* constants live in the Office typelib, not Excel's, so
     msoTextOrientationHorizontal is unavailable - use the literal 1.

ATTRITION RATE IN A PIVOT
-------------------------
An attrition RATE is the AVERAGE of AttritionFlag (1/0), not a count. Using
Count would give headcount and look plausible while being wrong, so every
attrition pivot below uses xlAverage and is formatted as a percentage.

Requires: Microsoft Excel + pywin32.
Run: python Python/05_build_dashboard.py
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import pandas as pd
import win32com.client as win32
from win32com.client import constants as c

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "Dataset" / "HR Employee Data - Cleaned.csv"
OUT = ROOT / "Excel Dashboard" / "HR Dashboard.xlsx"
OUT.parent.mkdir(parents=True, exist_ok=True)

MSO_HORIZONTAL = 1          # Office constant, not in Excel's typelib


def bgr(hex_rgb: str) -> int:
    """Excel COM wants BGR, not RGB."""
    r, g, b = int(hex_rgb[0:2], 16), int(hex_rgb[2:4], 16), int(hex_rgb[4:6], 16)
    return b * 65536 + g * 256 + r


# Corporate HR palette - navy/teal, deliberately not a consumer-brand look.
NAVY = bgr("1F3A5F")
TEAL = bgr("2E8B8B")
AMBER = bgr("E8A33D")
RED = bgr("C4453C")
DARK = bgr("1C2833")
WHITE = bgr("FFFFFF")
LIGHT_BG = bgr("F4F6F8")
GREY_TXT = bgr("5A6672")
BORDER = bgr("DCE3EA")


def dispatch_excel(retries: int = 6):
    """Excel rejects calls while a prior instance is still shutting down."""
    for attempt in range(retries):
        try:
            return win32.gencache.EnsureDispatch("Excel.Application")
        except Exception as exc:
            print(f"  [retry {attempt+1}/{retries}] Excel busy: {str(exc)[:60]}")
            time.sleep(4)
    raise RuntimeError("Could not start Excel. Close open Excel windows and re-run.")


def main() -> None:
    df = pd.read_csv(CLEAN)

    # Only the columns the dashboard uses. A cache over 48 columns makes the
    # field list unusable and the file needlessly large.
    cols = {
        "EmployeeNumber": "Employee ID",
        "Department": "Department",
        "JobRole": "Job Role",
        "Gender": "Gender",
        "MaritalStatus": "Marital Status",
        "EducationLabel": "Education",
        "EducationField": "Education Field",
        "BusinessTravel": "Business Travel",
        "OverTime": "OverTime",
        "Attrition": "Attrition",
        "AttritionFlag": "Attrition Rate",      # averaged, not counted
        "MonthlyIncome": "Monthly Income",
        "Age": "Age",
        "AgeBand": "Age Band",
        "SalarySlab": "Salary Band",
        "TenureBand": "Tenure Band",
        "YearsAtCompany": "Years At Company",
        "JobLevel": "Job Level",
        "JobSatisfactionLabel": "Job Satisfaction",
        "WorkLifeBalanceLabel": "Work-Life Balance",
        "PerformanceRatingLabel": "Performance Rating",
        "StockOptionLevel": "Stock Options",
        "PromotionOverdue": "Promotion Overdue",
        "YearsSinceLastPromotion": "Years Since Promotion",
    }
    data = df[list(cols)].rename(columns=cols)
    # Promotion Overdue reads better as Yes/No than 1/0 on a chart axis.
    data["Promotion Overdue"] = data["Promotion Overdue"].map({1: "Overdue 3+ yrs",
                                                              0: "Promoted recently"})
    headers = list(data.columns)
    n_rows, n_cols = len(data), len(headers)
    print(f"[data] {n_rows:,} rows x {n_cols} cols")

    excel = dispatch_excel()
    excel.Visible = False
    excel.DisplayAlerts = False
    excel.ScreenUpdating = False

    try:
        wb = excel.Workbooks.Add()
        while wb.Sheets.Count > 1:
            wb.Sheets(wb.Sheets.Count).Delete()

        # ==================================================================
        # DATA SHEET
        # ==================================================================
        ws_data = wb.Sheets(1)
        ws_data.Name = "Data"
        ws_data.Range(ws_data.Cells(1, 1), ws_data.Cells(1, n_cols)).Value = [headers]
        # One bulk write. Row-by-row would take minutes over COM.
        values = data.astype(object).where(pd.notna(data), None).values.tolist()
        ws_data.Range(ws_data.Cells(2, 1),
                      ws_data.Cells(n_rows + 1, n_cols)).Value = values

        hdr = ws_data.Range(ws_data.Cells(1, 1), ws_data.Cells(1, n_cols))
        hdr.Interior.Color = NAVY
        hdr.Font.Color = WHITE
        hdr.Font.Bold = True
        ws_data.Rows(1).RowHeight = 22
        ws_data.Columns.AutoFit()
        ws_data.Range("A2").Select()
        excel.ActiveWindow.FreezePanes = True
        data_range = ws_data.Range(ws_data.Cells(1, 1),
                                   ws_data.Cells(n_rows + 1, n_cols))
        print("[excel] data sheet written")

        # ==================================================================
        # PIVOTS
        # ==================================================================
        ws_piv = wb.Sheets.Add(After=ws_data)
        ws_piv.Name = "Pivots"
        cache = wb.PivotCaches().Create(SourceType=c.xlDatabase,
                                        SourceData=data_range)

        def make_pivot(name, row_field, dest, value_field="Attrition Rate",
                       func=c.xlAverage, fmt="0.0%", sort_desc=True,
                       top_n=None, bottom=False):
            pt = cache.CreatePivotTable(TableDestination=ws_piv.Range(dest),
                                        TableName=name)
            pf = pt.PivotFields(row_field)
            pf.Orientation = c.xlRowField
            pf.Position = 1
            fld = pt.AddDataField(pt.PivotFields(value_field), f"{name}_v", func)
            fld.NumberFormat = fmt
            if top_n:
                # PivotFilters, not AutoShow - AutoShow throws on wide fields.
                pf.PivotFilters.Add2(
                    c.xlBottomCount if bottom else c.xlTopCount, fld, top_n)
            if sort_desc:
                pf.AutoSort(c.xlAscending if bottom else c.xlDescending, fld.Name)
            return pt

        pivots = [
            # (name, row field, dest, value, agg, format)
            ("pvDeptAttr",   "Department",         "A1"),
            ("pvGenderAttr", "Gender",             "D1"),
            ("pvAgeAttr",    "Age Band",           "G1"),
            ("pvOTAttr",     "OverTime",           "M1"),
            ("pvEduAttr",    "Education",          "P1"),
            ("pvJobSatAttr", "Job Satisfaction",   "S1"),
            ("pvPromoAttr",  "Promotion Overdue",  "V1"),
        ]
        for name, fld, dest in pivots:
            # Age/Education/Satisfaction read better in natural order than
            # sorted by value - a band chart should ascend, not rank.
            natural = fld in ("Age Band", "Education", "Job Satisfaction")
            make_pivot(name, fld, dest, sort_desc=not natural)

        # Salary distribution = HEADCOUNT per band (a count, not a rate).
        # sort_desc=False keeps pivot order, but pivot order is ALPHABETICAL,
        # which puts "10K-15K" before "3K-6K" and makes the chart nonsense.
        # The explicit ordering is applied after creation, below.
        make_pivot("pvSalaryDist", "Salary Band", "J1",
                   value_field="Employee ID", func=c.xlCount, fmt="#,##0",
                   sort_desc=False)
        # Department headcount
        make_pivot("pvDeptHead", "Department", "Y1",
                   value_field="Employee ID", func=c.xlCount, fmt="#,##0")
        # Performance rating headcount
        make_pivot("pvPerfDist", "Performance Rating", "AB1",
                   value_field="Employee ID", func=c.xlCount, fmt="#,##0",
                   sort_desc=False)
        # Worst job roles by attrition (top 6)
        make_pivot("pvRoleAttr", "Job Role", "AE1", top_n=6)

        # KPI pivot (single grand total per measure)
        pt_kpi = cache.CreatePivotTable(TableDestination=ws_piv.Range("AH3"),
                                        TableName="pvKPI")
        for fld, fn, fmt in [("Employee ID", c.xlCount, "#,##0"),
                             ("Attrition Rate", c.xlAverage, "0.0%"),
                             ("Monthly Income", c.xlAverage, "#,##0"),
                             ("Age", c.xlAverage, "0.0"),
                             ("Years At Company", c.xlAverage, "0.0")]:
            d_ = pt_kpi.AddDataField(pt_kpi.PivotFields(fld),
                                     f"kpi_{fld}"[:40], fn)
            d_.NumberFormat = fmt

        all_pivots = ["pvDeptAttr", "pvGenderAttr", "pvAgeAttr", "pvSalaryDist",
                      "pvOTAttr", "pvEduAttr", "pvJobSatAttr", "pvPromoAttr",
                      "pvDeptHead", "pvPerfDist", "pvRoleAttr", "pvKPI"]
        print(f"[excel] {len(all_pivots)} pivot tables created")

        # ---- Force a MEANINGFUL order on ordered-category pivots ----------
        # Salary bands are text, so Excel sorts them alphabetically: "10K-15K"
        # lands before "3K-6K" and the distribution reads as noise. Explicit
        # PivotItem positioning is the only reliable fix for a text field with
        # an inherent order.
        ORDERED = {
            "pvSalaryDist": ("Salary Band",
                             ["<3K", "3K-6K", "6K-10K", "10K-15K", "15K+"]),
        }
        for pt_name, (fld_name, order) in ORDERED.items():
            pf = ws_piv.PivotTables(pt_name).PivotFields(fld_name)
            pf.AutoSort(c.xlManual, fld_name)     # release the automatic sort
            pos = 1
            for item in order:
                try:
                    pf.PivotItems(item).Position = pos
                    pos += 1
                except Exception:
                    pass                          # band absent after filtering
        print("[excel] ordered-category pivots sequenced")

        # ==================================================================
        # DASHBOARD SHEET
        # ==================================================================
        ws = wb.Sheets.Add(Before=ws_data)
        ws.Name = "Dashboard"
        ws.Cells.Interior.Color = LIGHT_BG
        ws.Cells.Font.Name = "Segoe UI"
        excel.ActiveWindow.DisplayGridlines = False

        # Column grid: 6 KPI cards x (1 narrow accent strip + 2 content cols).
        # Widths chosen so the 18-column content grid totals ~1400pt.
        for col in range(1, 19):
            ws.Columns(col).ColumnWidth = 0.6 if (col - 1) % 3 == 0 else 15.9

        # ---- Header ------------------------------------------------------
        ws.Range("A1:R3").Merge()
        head = ws.Range("A1:R3")
        head.Interior.Color = NAVY
        head.Value = "   HR Analytics  |  Workforce & Attrition Dashboard"
        head.Font.Size = 24
        head.Font.Bold = True
        head.Font.Color = WHITE
        head.HorizontalAlignment = c.xlLeft
        head.VerticalAlignment = c.xlCenter
        ws.Rows("1:3").RowHeight = 17

        ws.Range("A4:R4").Merge()
        sub = ws.Range("A4:R4")
        sub.Interior.Color = TEAL
        sub.Value = (f"   {n_rows:,} employees   |   3 departments   |   "
                     f"9 job roles   |   company attrition "
                     f"{100*df.AttritionFlag.mean():.2f}%   |   "
                     "point-in-time snapshot")
        sub.Font.Size = 10
        sub.Font.Color = WHITE
        sub.VerticalAlignment = c.xlCenter
        ws.Rows("4").RowHeight = 20
        ws.Rows("5").RowHeight = 8

        # ---- KPI cards (live formulas, not frozen values) ----------------
        A = f"Data!K2:K{n_rows+1}"    # Attrition Rate flag
        I = f"Data!L2:L{n_rows+1}"    # Monthly Income
        AG = f"Data!M2:M{n_rows+1}"   # Age
        Y = f"Data!Q2:Q{n_rows+1}"    # Years At Company
        E = f"Data!A2:A{n_rows+1}"    # Employee ID
        J = f"Data!S2:S{n_rows+1}"    # Job Satisfaction label

        kpis = [
            ("TOTAL EMPLOYEES", f'=TEXT(COUNT({E}),"#,##0")',      NAVY,  "Headcount"),
            ("ATTRITION RATE",  f'=TEXT(AVERAGE({A}),"0.0%")',      RED,   "Leavers ÷ headcount"),
            ("AVG SALARY",      f'=TEXT(AVERAGE({I}),"$#,##0")',    TEAL,  "Monthly income"),
            ("AVG AGE",         f'=TEXT(AVERAGE({AG}),"0.0")&" yrs"', NAVY, "Workforce age"),
            ("AVG TENURE",      f'=TEXT(AVERAGE({Y}),"0.0")&" yrs"', NAVY, "Years at company"),
            ("AVG SATISFACTION",
             f'=TEXT(SUMPRODUCT(VALUE(LEFT({J},1)))/COUNT({E}),"0.00")&" / 4"',
             AMBER, "Job satisfaction score"),
        ]
        ws.Rows("6:9").RowHeight = 19
        for idx, (label, formula, colour, hint) in enumerate(kpis):
            c0 = 1 + idx * 3
            card = ws.Range(ws.Cells(6, c0), ws.Cells(9, c0 + 2))
            card.Interior.Color = WHITE
            card.Borders.Color = BORDER
            card.Borders.Weight = c.xlThin
            ws.Range(ws.Cells(6, c0), ws.Cells(9, c0)).Interior.Color = colour

            lbl = ws.Range(ws.Cells(6, c0 + 1), ws.Cells(6, c0 + 2))
            lbl.Merge(); lbl.Value = label
            lbl.Font.Size = 9; lbl.Font.Bold = True; lbl.Font.Color = GREY_TXT
            lbl.VerticalAlignment = c.xlBottom

            val = ws.Range(ws.Cells(7, c0 + 1), ws.Cells(8, c0 + 2))
            val.Merge()
            val.Formula = formula          # live: recalculates on refresh
            val.Font.Size = 19; val.Font.Bold = True; val.Font.Color = DARK
            val.VerticalAlignment = c.xlCenter

            note = ws.Range(ws.Cells(9, c0 + 1), ws.Cells(9, c0 + 2))
            note.Merge(); note.Value = hint
            note.Font.Size = 8; note.Font.Color = GREY_TXT
            note.VerticalAlignment = c.xlTop
        print("[excel] KPI cards built")

        # ---- Section label + measured grid -------------------------------
        ws.Rows("10").RowHeight = 8
        ws.Rows("11").RowHeight = 20
        sec = ws.Range(ws.Cells(11, 1), ws.Cells(11, 18))
        sec.Merge()
        sec.Value = "  ATTRITION ANALYSIS   (all charts filter together via the slicers below)"
        sec.Font.Size = 10; sec.Font.Bold = True; sec.Font.Color = GREY_TXT
        sec.VerticalAlignment = c.xlCenter
        ws.Rows("12").RowHeight = 6

        # Derive chart coordinates from REAL geometry. Column-width-to-points
        # conversion is font dependent, so hardcoded points drift out of
        # alignment with the KPI cards.
        GRID_LEFT = ws.Range("A6").Left
        last_cell = ws.Cells(6, 18)
        GRID_W = last_cell.Left + last_cell.Width - GRID_LEFT
        GAP = 10.0
        ROW_H = 205.0
        row_top = [ws.Range("A13").Top]
        for i in range(1, 3):
            row_top.append(row_top[-1] + ROW_H + GAP)

        def grid(cols: int, span: int, index: int):
            unit = (GRID_W - GAP * (cols - 1)) / cols
            return GRID_LEFT + index * (unit + GAP), unit * span + GAP * (span - 1)

        print(f"[excel] content grid: width={GRID_W:.0f}pt")

        # ---- Charts ------------------------------------------------------
        # Chart type chosen by what the data has to say:
        #   column  -> few discrete categories
        #   bar     -> ranking with long labels
        #   doughnut-> a 2-part share where the split IS the message
        r3 = [grid(3, 1, i) for i in range(3)]
        r4 = [grid(4, 1, i) for i in range(4)]

        specs = [
            ("dept",    "pvDeptAttr",   c.xlColumnClustered, "Attrition Rate by Department",
             (*r3[0], 0), RED),
            ("role",    "pvRoleAttr",   c.xlBarClustered,    "Attrition Rate — Worst 6 Job Roles",
             (*r3[1], 0), RED),
            ("overtime","pvOTAttr",     c.xlColumnClustered, "Attrition Rate by Overtime",
             (*r3[2], 0), RED),

            ("age",     "pvAgeAttr",    c.xlColumnClustered, "Attrition Rate by Age Band",
             (*r4[0], 1), AMBER),
            ("gender",  "pvGenderAttr", c.xlColumnClustered, "Attrition Rate by Gender",
             (*r4[1], 1), TEAL),
            ("jobsat",  "pvJobSatAttr", c.xlColumnClustered, "Attrition Rate by Job Satisfaction",
             (*r4[2], 1), AMBER),
            ("promo",   "pvPromoAttr",  c.xlColumnClustered, "Attrition by Promotion Status",
             (*r4[3], 1), TEAL),

            ("salary",  "pvSalaryDist", c.xlColumnClustered, "Headcount by Salary Band",
             (*r4[0], 2), NAVY),
            ("edu",     "pvEduAttr",    c.xlBarClustered,    "Attrition Rate by Education",
             (*r4[1], 2), AMBER),
            ("perf",    "pvPerfDist",   c.xlColumnClustered, "Headcount by Performance Rating",
             (*r4[2], 2), NAVY),
            ("headcount","pvDeptHead",  c.xlDoughnut,        "Headcount Share by Department",
             (*r4[3], 2), TEAL),
        ]

        for key, pt_name, ctype, title_txt, (l, w, row_i), colour in specs:
            src = ws_piv.PivotTables(pt_name).TableRange1
            co = ws.Shapes.AddChart2(-1, ctype, l, row_top[row_i], w, ROW_H)
            ch = co.Chart
            ch.SetSourceData(src)
            ch.HasTitle = True
            ch.ChartTitle.Text = title_txt
            ch.ChartTitle.Font.Size = 11
            ch.ChartTitle.Font.Bold = True
            ch.ChartTitle.Font.Color = DARK
            ch.ChartTitle.Font.Name = "Segoe UI"
            ch.HasLegend = (ctype == c.xlDoughnut)

            if ctype == c.xlDoughnut:
                ch.Legend.Position = c.xlLegendPositionBottom
                ch.Legend.Font.Size = 8.5
                try:
                    ch.ApplyDataLabels(c.xlDataLabelsShowPercent)
                except Exception:
                    pass
            else:
                try:
                    ch.SeriesCollection(1).Format.Fill.ForeColor.RGB = colour
                    ch.SeriesCollection(1).HasDataLabels = True
                    dl = ch.SeriesCollection(1).DataLabels
                    dl.Font.Size = 8
                    dl.Font.Color = DARK
                except Exception:
                    pass
                # Ranking bars read largest-at-top only with the axis reversed.
                if ctype == c.xlBarClustered:
                    try:
                        ch.Axes(c.xlCategory).ReversePlotOrder = True
                    except Exception:
                        pass

            ch.ChartArea.Format.Fill.ForeColor.RGB = WHITE
            ch.ChartArea.Format.Line.ForeColor.RGB = BORDER
            ch.ChartArea.Font.Name = "Segoe UI"
            ch.ChartArea.Font.Size = 8.5

            # Force the value axis to start at ZERO. Excel auto-scales from a
            # non-zero baseline, which visually exaggerates small differences -
            # a 14.8% vs 17.0% gender gap can be made to look like 3x. On a
            # chart that informs people decisions, that is not acceptable.
            if ctype != c.xlDoughnut:
                try:
                    ch.Axes(c.xlValue).MinimumScale = 0
                except Exception:
                    pass

            # Field buttons are clutter when slicers do the filtering.
            try:
                ch.ShowAllFieldButtons = False
            except Exception:
                pass
            co.Name = f"chart_{key}"
        print(f"[excel] {len(specs)} charts created")

        # ---- Slicers -----------------------------------------------------
        # Each slicer connects to EVERY pivot: one click refilters the whole
        # dashboard. A slicer wired to one chart is a demo, not a tool.
        #
        # Position from the LAST USED chart row (index 2), not row_top[3] -
        # there are only three chart rows, so anchoring to a fourth leaves a
        # large dead band above the filters.
        slicer_label_top = row_top[2] + ROW_H + GAP * 2
        slicer_top = slicer_label_top + 22
        SL_H = 118.0
        fields = ["Department", "Gender", "Education", "Job Role",
                  "Marital Status", "Business Travel", "OverTime"]
        n_sl = len(fields)
        sl_unit = (GRID_W - GAP * (n_sl - 1)) / n_sl

        sl_lbl = ws.Shapes.AddTextbox(MSO_HORIZONTAL, GRID_LEFT,
                                      slicer_label_top, GRID_W, 20)
        sl_lbl.TextFrame2.TextRange.Text = (
            "  FILTERS — click any value to refilter every chart above "
            "(Ctrl+click for multiple, or the clear icon to reset)")
        tlr = sl_lbl.TextFrame2.TextRange
        tlr.Font.Size = 9.5
        tlr.Font.Bold = True
        tlr.Font.Fill.ForeColor.RGB = GREY_TXT
        tlr.Font.Name = "Segoe UI"
        sl_lbl.Line.Visible = False
        sl_lbl.Fill.Visible = False

        first_pt = ws_piv.PivotTables("pvDeptAttr")
        made = 0
        for i, field in enumerate(fields):
            try:
                sc = wb.SlicerCaches.Add2(first_pt, field)
                for name in all_pivots:
                    try:
                        sc.PivotTables.AddPivotTable(ws_piv.PivotTables(name))
                    except Exception:
                        pass
                # NAMED args, Level omitted - see module docstring gotcha #1.
                sl = sc.Slicers.Add(
                    ws, Name=f"Slicer_{field.replace(' ', '_').replace('-', '_')}",
                    Caption=field,
                    Top=slicer_top, Left=GRID_LEFT + i * (sl_unit + GAP),
                    Width=sl_unit, Height=SL_H)
                sl.NumberOfColumns = 1
                try:
                    sl.Style = "SlicerStyleLight2"
                except Exception:
                    pass
                made += 1
            except Exception as e:
                print(f"  [warn] slicer '{field}': {str(e)[:100]}")
        print(f"[excel] {made}/{n_sl} slicers created")
        if made < n_sl:
            raise RuntimeError(f"only {made} slicers created - the dashboard "
                               "would ship without working filters")

        # ---- Footer ------------------------------------------------------
        footer_top = slicer_top + SL_H + GAP * 2
        note = ws.Shapes.AddTextbox(MSO_HORIZONTAL, GRID_LEFT, footer_top,
                                    GRID_W, 52)
        note.TextFrame2.TextRange.Text = (
            "Source: IBM HR Employee Attrition (1,470 employees, point-in-time "
            "snapshot)   |   Pipeline: CSV -> Python cleaning -> MySQL -> "
            "PivotTables   |   "
            "Attrition rate = AVERAGE of a 1/0 flag, not a count.   |   "
            "CAVEAT: no hire or termination dates exist, so no time trend is "
            "possible. All figures are descriptive associations, not causal "
            "effects. Segments under 30 employees are directional only.")
        tr = note.TextFrame2.TextRange
        tr.Font.Size = 8
        tr.Font.Fill.ForeColor.RGB = GREY_TXT
        tr.Font.Name = "Segoe UI"
        note.Line.Visible = False
        note.Fill.Visible = False

        # ---- Capture range from real geometry ----------------------------
        content_bottom = footer_top + 56
        last_row = 13
        while ws.Cells(last_row, 1).Top < content_bottom and last_row < 400:
            last_row += 1
        ws.PageSetup.PrintArea = f"$A$1:$R${last_row}"
        ws.Names.Add("DashboardCapture", f"=Dashboard!$A$1:$R${last_row}")
        print(f"[excel] capture range A1:R{last_row}")

        ws.Range("A1").Select()
        excel.ActiveWindow.Zoom = 75

        # Hide working sheets - an HR director should see the Dashboard only.
        ws_piv.Visible = 2          # xlSheetVeryHidden
        ws_data.Visible = 0         # xlSheetHidden (still refreshable)
        wb.Sheets("Dashboard").Activate()

        if OUT.exists():
            for attempt in range(5):
                try:
                    OUT.unlink()
                    break
                except PermissionError:
                    print(f"  [retry {attempt+1}/5] output locked - close it in Excel")
                    time.sleep(3)
            else:
                raise RuntimeError(f"Cannot overwrite {OUT} - it is open elsewhere.")
        wb.SaveAs(str(OUT), FileFormat=51)
        print(f"[saved] {OUT}")
        wb.Close(SaveChanges=False)

    finally:
        excel.ScreenUpdating = True
        try:
            excel.Quit()
        except Exception:
            pass


if __name__ == "__main__":
    main()
