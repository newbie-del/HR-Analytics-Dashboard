# Repository Guide

This file is a quick orientation layer for reviewers who want to inspect the
project without reading every script first.

## Review Order

1. `README.md` - business overview, dashboard preview, findings, caveats.
2. `PROJECT_PROVENANCE.txt` - data source, build log, what is real vs assumed.
3. `Reports/data_quality_report.md` - the full audit of the raw extract.
4. `Python/01_data_cleaning.py` - validation, ordinal decoding, feature engineering.
5. `SQL/01_database.sql` and `SQL/02_data_cleaning.sql` - schema and the validation gate.
6. `SQL/04_business_analysis.sql` - the 42 business questions and their answers.
7. `Python/07_verify_claims.py` - asserts every README number against the data.
8. `Excel Dashboard/HR Dashboard.xlsx` - final interactive dashboard.

## What To Verify First

- Row reconciliation: 1,470 rows in, 1,470 rows out - the clean file drops no one.
- Column count: 35 raw minus 3 zero-variance columns plus 16 engineered equals 48.
- Payroll reconciliation: $9,559,309 monthly payroll is identical before and after cleaning.
- The promotion reversal: raw says overdue employees leave *less*; controlling for
  tenure reverses it. See section 12 of the README and `Q25` in the SQL.
- Claim verification: `Python/07_verify_claims.py` ends at 126 PASS / 0 FAIL.
- Dashboard provenance: the preview image is exported from the workbook, not mocked.

## Known Caveats

- The SQL files are written in MySQL 8.0 syntax but were **not executed** against a
  live server; the same logic was reproduced in pandas and both agree on every KPI.
- Two brief items - hiring trends and manager performance - were deliberately omitted
  because the dataset carries no hire dates and no manager identifier. This is stated
  in the README rather than faked.

## Branch Convention

The repository uses numbered branches to mirror project build phases:

- `01-project-provenance`
- `02-dataset`
- `03-python-cleaning`
- `04-cleaned-dataset`
- `05-python-eda`
- `06-python-visuals`
- `07-sql-schema`
- `08-sql-eda`
- `09-business-questions`
- `10-advanced-sql`
- `11-excel-export`
- `12-dashboard-automation`
- `13-verification`
- `14-reports`
- `15-chart-assets`
- `16-dashboard-workbook`
- `17-readme-assets`
- `18-professional-readme`
- `19-repository-guide`
- `final`

`main` contains the complete portfolio-ready version.
