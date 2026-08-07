"""
HR ANALYTICS  |  08 - BUSINESS INSIGHTS REPORT (PDF)
====================================================

Generates `Reports/Business Insights.pdf` - the executive deliverable.

Built with PyMuPDF's Story API (HTML + CSS -> paginated PDF), so the report has
real typography, automatic pagination and embedded charts rather than being a
wall of monospaced text.

Every figure in this report is asserted by `07_verify_claims.py`.

Run: python Python/08_business_report.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import fitz  # PyMuPDF

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
IMG = ROOT / "Images"
OUT = ROOT / "Reports" / "Business Insights.pdf"
f = json.loads((ROOT / "Reports" / "eda_output.json").read_text(encoding="utf-8"))

NAVY, TEAL, RED, AMBER, GREY = "#1F3A5F", "#2E8B8B", "#C4453C", "#E8A33D", "#5A6672"

CSS = f"""
* {{ font-family: sans-serif; }}
body {{ font-size: 9.6pt; color: #1C2833; line-height: 1.45; }}
h1 {{ font-size: 25pt; color: {NAVY}; margin: 0 0 2pt 0; }}
h2 {{ font-size: 14pt; color: {NAVY}; margin: 20pt 0 6pt 0;
      border-bottom: 1.5px solid {TEAL}; padding-bottom: 3pt; }}
h3 {{ font-size: 11pt; color: {NAVY}; margin: 13pt 0 3pt 0; }}
p  {{ margin: 0 0 7pt 0; }}
.sub {{ font-size: 10.5pt; color: {GREY}; margin-bottom: 14pt; }}
.meta {{ font-size: 8.2pt; color: {GREY}; }}
.kpi {{ background: #F4F6F8; padding: 9pt; margin-bottom: 12pt; }}
.kpi b {{ color: {NAVY}; }}
.finding {{ margin: 0 0 11pt 0; }}
.finding .num {{ color: {RED}; font-weight: bold; }}
.action {{ color: {TEAL}; }}
.warn {{ background: #FDF3F2; border-left: 3px solid {RED}; padding: 9pt;
         margin: 10pt 0; }}
.note {{ background: #F4F6F8; border-left: 3px solid {GREY}; padding: 9pt;
         margin: 10pt 0; font-size: 9pt; }}
table {{ width: 100%; border-collapse: collapse; margin: 8pt 0 12pt 0;
         font-size: 8.6pt; }}
th {{ background: {NAVY}; color: #fff; padding: 5pt; text-align: left; }}
td {{ padding: 4.5pt 5pt; border-bottom: 0.5px solid #DCE3EA; }}
.r {{ text-align: right; }}
img {{ width: 100%; margin: 6pt 0 10pt 0; }}
.cap {{ font-size: 8pt; color: {GREY}; margin: -6pt 0 12pt 0; }}
"""


def img_tag(name: str) -> str:
    # Relative filename only. Story resolves it through the Archive passed in
    # main(); an absolute path is silently ignored and the image never renders.
    return f'<img src="{Path(name).stem}.jpg" />'


HTML = f"""
<h1>HR Analytics: Attrition Report</h1>
<div class="sub">Workforce, attrition and retention analysis &mdash; 1,470 employees</div>
<div class="meta">Source: IBM HR Employee Attrition (point-in-time snapshot) &nbsp;|&nbsp;
Pipeline: Python &rarr; MySQL &rarr; Excel &nbsp;|&nbsp;
Every figure is machine-verified against the source data.</div>

<h2>Executive Summary</h2>
<div class="kpi">
<b>1,470</b> employees &nbsp;&bull;&nbsp; <b>237</b> leavers &nbsp;&bull;&nbsp;
<b>16.12%</b> attrition &nbsp;&bull;&nbsp;
<b>$9.56M</b> monthly payroll &nbsp;&bull;&nbsp;
<b>$1.13M</b> monthly payroll lost to attrition (11.87%)
</div>

<p>The company loses roughly one in six employees. That attrition is <b>not
random</b>: it concentrates in identifiable, largely controllable conditions.
Three findings account for most of it.</p>

<p><b>1. Overtime is the strongest controllable driver.</b> Employees working
overtime leave at <span class="num">30.53%</span> versus 10.44% without
&mdash; <b>2.9&times;</b> the rate. They are 28.3% of the workforce but
<b>53.6% of all leavers</b>.</p>

<p><b>2. The first year is a cliff.</b> First-year attrition is
<span class="num">34.88%</span>, contributing <b>31.7% of all departures</b>.
Nearly a third of the problem is an onboarding problem, not a retention one.</p>

<p><b>3. Performance does not predict who leaves.</b> The correlation is
<span class="num">+0.003</span>. The company is losing strong and weak
performers at the same rate &mdash; attrition is driven by working conditions,
not by capability sorting.</p>

<p class="action"><b>Bottom line:</b> attrition costs approximately
<b>$13.6M in annualised salary</b> and <b>$6.8M in replacement cost</b>.
The largest lever &mdash; overtime &mdash; is a management decision, not an
employee attribute, and can be changed without a budget increase.</p>

{img_tag("12_attrition_driver_ranking.png")}
<div class="cap">Attrition lift by segment. Lift = segment rate &divide; the
16.12% company baseline. Segments overlap, so rows must not be summed.</div>

<h2>1. Who Is Leaving</h2>

<h3>By department and role</h3>
<table>
<tr><th>Segment</th><th class="r">Headcount</th><th class="r">Attrition</th>
<th class="r">Lift</th><th>Read</th></tr>
<tr><td>Sales</td><td class="r">446</td><td class="r">20.63%</td>
<td class="r">1.28&times;</td><td>Worst department by rate</td></tr>
<tr><td>Human Resources</td><td class="r">63</td><td class="r">19.05%</td>
<td class="r">1.18&times;</td><td>Small base &mdash; directional</td></tr>
<tr><td>Research &amp; Development</td><td class="r">961</td><td class="r">13.84%</td>
<td class="r">0.86&times;</td><td>Best rate, but <b>56% of all leavers</b></td></tr>
<tr><td>Sales Representative</td><td class="r">83</td><td class="r">39.76%</td>
<td class="r">2.47&times;</td><td>Worst role in the company</td></tr>
</table>

<div class="note"><b>Rate versus count.</b> R&amp;D has the lowest attrition
rate and the most leavers, because it employs 961 of 1,470 people. Ranking by
leaver count would target the healthiest department; ranking by rate alone
would miss the majority of actual departures. Both numbers are needed.</div>

{img_tag("01_attrition_overview.png")}

<h3>By tenure and age</h3>
<p>Attrition falls steeply with both tenure and seniority. First-year employees
leave at <span class="num">34.88%</span> (n=215); employees aged 18&ndash;25
leave at <span class="num">35.77%</span> (n=123). Job Level 1 attrition is
<b>26.34%</b> against <b>4.72%</b> at Level 4 &mdash; a 5.6&times; spread.
Median tenure is 3 years for leavers versus 6 for stayers.</p>

{img_tag("03_age_tenure_attrition.png")}

<h2>2. Why They Leave</h2>

{img_tag("02_overtime_impact.png")}
<div class="cap">Overtime alone drives 2.9&times; attrition. Combined with low
job satisfaction it reaches 35.71% (n=84) &mdash; the highest-risk profile in
the company.</div>

<table>
<tr><th>Driver</th><th class="r">Attrition</th><th class="r">Lift</th>
<th class="r">n</th><th>Controllable?</th></tr>
<tr><td>Overtime</td><td class="r">30.53%</td><td class="r">1.89&times;</td>
<td class="r">416</td><td>Yes &mdash; management decision</td></tr>
<tr><td>Poor work-life balance</td><td class="r">31.25%</td><td class="r">1.94&times;</td>
<td class="r">80</td><td>Yes &mdash; workload and scheduling</td></tr>
<tr><td>No stock options</td><td class="r">24.41%</td><td class="r">1.51&times;</td>
<td class="r">631</td><td>Yes &mdash; deferred, conditional cost</td></tr>
<tr><td>Frequent travel</td><td class="r">24.91%</td><td class="r">1.55&times;</td>
<td class="r">277</td><td>Yes &mdash; assignment rotation</td></tr>
<tr><td>Low environment satisfaction</td><td class="r">25.35%</td><td class="r">1.57&times;</td>
<td class="r">284</td><td>Partly &mdash; facilities, management</td></tr>
<tr><td>Salary below $3K</td><td class="r">28.61%</td><td class="r">1.77&times;</td>
<td class="r">395</td><td>Yes, but mostly a Level 1 effect</td></tr>
<tr><td>Age 18&ndash;25</td><td class="r">35.77%</td><td class="r">2.22&times;</td>
<td class="r">123</td><td>No &mdash; but the experience is</td></tr>
</table>

{img_tag("06_satisfaction_drivers.png")}

<h2>3. Is Pay the Problem?</h2>

<p>The raw comparison suggests a severe pay gap: leavers earn a median of
<b>$3,202</b> versus <b>$5,204</b> for stayers &mdash; a
<span class="num">38.5%</span> gap. <b>That figure is misleading.</b> Leavers
average job level 1.6 against 2.1 for stayers, so most of the "pay gap" is a
seniority gap.</p>

<p>Controlling for job level, the gap largely disappears:</p>

<table>
<tr><th>Job level</th><th class="r">Stayer avg</th><th class="r">Leaver avg</th>
<th class="r">Gap</th><th>Verdict</th></tr>
<tr><td>Level 1</td><td class="r">$2,719</td><td class="r">$2,437</td>
<td class="r">&minus;10.4%</td><td>Real, worth addressing</td></tr>
<tr><td>Level 2</td><td class="r">$5,335</td><td class="r">$5,346</td>
<td class="r">+0.2%</td><td>No gap</td></tr>
<tr><td>Level 3</td><td class="r">$9,983</td><td class="r">$9,887</td>
<td class="r">&minus;1.0%</td><td>No gap</td></tr>
<tr><td>Level 4</td><td class="r">$16,307</td><td class="r">$13,194</td>
<td class="r"><b>&minus;19.1%</b></td><td><b>Investigate</b></td></tr>
<tr><td>Level 5</td><td class="r">$19,200</td><td class="r">$19,545</td>
<td class="r">+1.8%</td><td>No gap</td></tr>
</table>

<p class="action"><b>Recommendation:</b> two targeted corrections &mdash;
Level 4 (&minus;19%) and Level 1 (&minus;10%) &mdash; not a company-wide pay
review. Everywhere else, pay is not the driver and an increase would be wasted
budget. Note "underpaid" here means relative to <i>internal</i> peers; no
external market benchmark was available.</p>

{img_tag("04_salary_analysis.png")}

<h2>4. A Finding That Reversed Under Scrutiny</h2>

<div class="warn">
<b>Simpson's paradox in the promotion analysis.</b><br/><br/>
The raw data says promotion-overdue employees leave <b>less</b> (13.67%) than
recently-promoted ones (16.96%). Taken at face value, HR would de-prioritise
promotions.<br/><br/>
<b>That conclusion would be wrong.</b> "Overdue" requires 3+ years since
promotion, so the group <b>structurally cannot contain a first-year hire</b>
&mdash; and first-year hires leave at 34.88%. They all sit in the comparison
group, inflating its rate.<br/><br/>
Controlling for tenure <b>reverses the direction</b>: among employees with 5+
years tenure, overdue attrition is <b>13.62%</b> versus <b>8.80%</b> &mdash;
a <b>1.55&times;</b> risk. Career stagnation is a real driver after all.
</div>

<table>
<tr><th>Tenure band</th><th class="r">Promoted recently</th>
<th class="r">Overdue 3+ yrs</th><th>Verdict</th></tr>
<tr><td>0&ndash;1 yr</td><td class="r">34.88% (n=215)</td><td class="r">&mdash;</td>
<td>Structurally impossible</td></tr>
<tr><td>2&ndash;3 yrs</td><td class="r">18.43% (n=255)</td><td class="r">&mdash;</td>
<td>Structurally impossible</td></tr>
<tr><td>4&ndash;5 yrs</td><td class="r">13.03% (n=284)</td><td class="r">13.64% (n=22)</td>
<td>Overdue worse</td></tr>
<tr><td>6&ndash;10 yrs</td><td class="r">9.03% (n=277)</td><td class="r"><b>17.54%</b> (n=171)</td>
<td>Overdue 1.9&times; worse</td></tr>
<tr><td>10+ yrs</td><td class="r">3.03% (n=66)</td><td class="r"><b>10.00%</b> (n=180)</td>
<td>Overdue 3.3&times; worse</td></tr>
</table>

{img_tag("07_promotion_analysis.png")}

<p class="action"><b>Recommendation:</b> <b>322 active high performers</b> are
overdue for promotion (26.1% of the active workforce). They form the talent
review shortlist. Reporting the raw number would have sent HR in the opposite
direction.</p>

<h2>5. A Process Problem: the Performance Rating Scale</h2>

<p>The appraisal scale has four values. <b>Only two are ever used:</b> 1,244
employees rated "3 Excellent" and 226 rated "4 Outstanding". Nobody is rated 1
or 2, and attrition is effectively identical across both used values (16.1%
versus 16.4%).</p>

<p class="action"><b>This is a finding about the HR process, not the employees.</b>
Performance data currently cannot differentiate anybody, which means it cannot
defensibly support pay, promotion or exit decisions. Recalibrating the appraisal
is a prerequisite for every future people decision that claims to be
merit-based.</p>

{img_tag("11_performance_training.png")}

<h2>6. Recommendations, Prioritised</h2>

<table>
<tr><th>Priority</th><th>Action</th><th>Evidence</th><th>Why first</th></tr>
<tr><td><b>P0</b></td><td>Cap sustained overtime</td>
<td>2.9&times; lift; 53.6% of leavers</td>
<td>Largest, cheapest, fully controllable</td></tr>
<tr><td><b>P0</b></td><td>Restructure 0&ndash;12 month onboarding</td>
<td>34.88%; 31.7% of leavers</td>
<td>Biggest single concentration of loss</td></tr>
<tr><td><b>P1</b></td><td>Act on the 144-person watch list</td>
<td>5+ risk factors each</td><td>Named people, available today</td></tr>
<tr><td><b>P1</b></td><td>Fix the Sales Representative role</td>
<td>39.76%; 2.5&times; lift</td><td>Worst role in the company</td></tr>
<tr><td><b>P1</b></td><td>Extend stock options to zero-option performers</td>
<td>24.41% vs 9.40%</td><td>Deferred cost, strong association</td></tr>
<tr><td><b>P2</b></td><td>Promotion review: 322 overdue performers</td>
<td>1.55&times; controlled lift</td><td>Real once tenure is controlled</td></tr>
<tr><td><b>P2</b></td><td>Correct Level 4 and Level 1 pay gaps</td>
<td>&minus;19.1% / &minus;10.4%</td><td>Targeted, not blanket</td></tr>
<tr><td><b>P2</b></td><td>Rotate frequent-travel assignments</td>
<td>3.1&times; lift</td><td>Policy change, no headcount cost</td></tr>
<tr><td><b>P3</b></td><td>Recalibrate the performance rating scale</td>
<td>2 of 4 values used</td><td>Unblocks future people decisions</td></tr>
</table>

<h3>The operational deliverable</h3>
<p><b>144 active employees</b> currently carry five or more risk factors
&mdash; 11.7% of the active workforce. They are listed by name, with risk
scores and salary, in <i>HR Analysis Output.xlsx &rarr; sheet 07 Retention
List</i>. Risk compounds rather than adds, which is why five is the threshold.</p>

<h2>7. Limitations</h2>

<div class="note">
<b>1. Point-in-time snapshot.</b> No hire or termination dates exist, so
<b>hiring trends and time-to-attrition cannot be computed</b> and are omitted
rather than estimated.<br/><br/>
<b>2. Association, not causation.</b> Overtime employees leave 2.9&times; more
often. Whether overtime causes leaving, or struggling teams generate both,
cannot be separated here.<br/><br/>
<b>3. No manager identifiers.</b> True manager-level attrition analysis is
impossible; only manager <i>tenure</i> is available.<br/><br/>
<b>4. Small segments.</b> Human Resources (n=63) and the no-training group
(n=54) are directional only and do not headline any recommendation.<br/><br/>
<b>5. Self-reported surveys</b> captured at an unknown point relative to exit.
Reverse causation is plausible.<br/><br/>
<b>6. Replacement cost is an assumption.</b> The 6-month multiplier is an
industry convention, not a measurement from this data.<br/><br/>
<b>7. No external salary benchmark.</b> "Underpaid" always means relative to
internal peers, never to market.
</div>

<div class="meta" style="margin-top:16pt;">
Generated by <b>Python/08_business_report.py</b>. Every figure is asserted
against the source data by <b>Python/07_verify_claims.py</b> (126 checks).
</div>
"""


def build_web_images() -> Path:
    """Downsample the charts to JPEG for embedding.

    The 150-dpi source PNGs embed as raw pixel data and push the PDF to ~28 MB,
    which is too heavy for a git repo and slow to open. JPEG at 55% scale is
    visually indistinguishable at report size and cuts the file by ~95%.
    The full-resolution PNGs stay in Images/ for any other use.
    """
    web = IMG / "_report_web"
    web.mkdir(exist_ok=True)
    for png in IMG.glob("*.png"):
        pix = fitz.Pixmap(str(png))
        if pix.alpha:                       # JPEG has no alpha channel
            pix = fitz.Pixmap(pix, 0)
        pix.shrink(1)                       # halve each dimension in place
        pix.save(str(web / f"{png.stem}.jpg"), jpg_quality=80)
    return web


def main() -> None:
    web = build_web_images()
    # Archive tells Story where to find the <img> files. An absolute path in
    # the src attribute is silently ignored, so this is required.
    story = fitz.Story(HTML, user_css=CSS, archive=fitz.Archive(str(web)))
    writer = fitz.DocumentWriter(str(OUT))
    # A4 portrait with generous margins - this is read on screen and printed.
    page_rect = fitz.paper_rect("a4")
    area = page_rect + (48, 46, -48, -46)

    more, pages = True, 0
    while more:
        dev = writer.begin_page(page_rect)
        more, _ = story.place(area)
        story.draw(dev)
        writer.end_page()
        pages += 1
        if pages > 40:                      # runaway guard
            break
    writer.close()

    # Add page numbers - a report without them is hard to reference in a meeting.
    doc = fitz.open(OUT)
    for i, page in enumerate(doc, 1):
        page.insert_text(
            fitz.Point(page_rect.width / 2 - 40, page_rect.height - 26),
            f"HR Analytics  |  page {i} of {doc.page_count}",
            fontsize=7.5, color=(0.35, 0.4, 0.45))
    doc.saveIncr()
    doc.close()

    print(f"[saved] {OUT}  ({pages} pages, {OUT.stat().st_size/1024:.0f} KB)")


if __name__ == "__main__":
    main()
