"""
HR ANALYTICS  |  06 - DASHBOARD PREVIEW EXPORT
==============================================

Exports `Images/Dashboard Preview.png` from the built workbook.

METHOD: print the Dashboard sheet to PDF using Excel's own renderer, then
rasterise page 1 with PyMuPDF.

Why not the clipboard route (Range.CopyPicture -> Chart.Paste -> Chart.Export):
it silently produces a BLANK image when Excel runs non-interactively, because
there is no active window to own the clipboard. It fails without erroring,
which is the worst kind of failure.

Run: python Python/06_export_preview.py
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import win32com.client as win32

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "Excel Dashboard" / "HR Dashboard.xlsx"
IMG_DIR = ROOT / "Images"
IMG_DIR.mkdir(parents=True, exist_ok=True)
OUT = IMG_DIR / "Dashboard Preview.png"
TMP_PDF = IMG_DIR / "_dash_tmp.pdf"

ZOOM = 2.0          # 2x render for a crisp README image


def dispatch_excel(retries: int = 6):
    for attempt in range(retries):
        try:
            return win32.gencache.EnsureDispatch("Excel.Application")
        except Exception as exc:
            print(f"  [retry {attempt+1}/{retries}] {str(exc)[:60]}")
            time.sleep(4)
    raise RuntimeError("Could not start Excel.")


def main() -> None:
    if not WB.exists():
        raise SystemExit(f"missing workbook: {WB}\nRun 05_build_dashboard.py first.")

    excel = dispatch_excel()
    excel.Visible = False
    excel.DisplayAlerts = False
    wb = None
    try:
        wb = excel.Workbooks.Open(str(WB))
        ws = wb.Sheets("Dashboard")
        ws.Activate()

        ps = ws.PageSetup
        ps.Orientation = 2            # xlLandscape
        ps.Zoom = False               # must be False before FitToPages applies
        ps.FitToPagesWide = 1
        ps.FitToPagesTall = 1
        # Use the range the builder measured from real object geometry.
        # A hardcoded range silently clips whatever sits below it.
        try:
            ps.PrintArea = wb.Names("DashboardCapture").RefersToRange.Address
        except Exception:
            ps.PrintArea = "$A$1:$R$80"
        for m in ("LeftMargin", "RightMargin", "TopMargin", "BottomMargin"):
            setattr(ps, m, 12)
        print(f"[range] {ps.PrintArea}")

        if TMP_PDF.exists():
            TMP_PDF.unlink()
        ws.ExportAsFixedFormat(Type=0, Filename=str(TMP_PDF), Quality=0)
        print(f"[pdf] exported")
    finally:
        if wb is not None:
            try:
                wb.Close(SaveChanges=False)
            except Exception:
                pass
        try:
            excel.Quit()
        except Exception:
            pass

    import fitz            # PyMuPDF
    doc = fitz.open(TMP_PDF)
    pix = doc[0].get_pixmap(matrix=fitz.Matrix(ZOOM, ZOOM))
    pix.save(OUT)
    doc.close()
    TMP_PDF.unlink(missing_ok=True)
    print(f"[saved] {OUT}  {pix.width}x{pix.height}px  "
          f"({OUT.stat().st_size/1024:.0f} KB)")


if __name__ == "__main__":
    main()
