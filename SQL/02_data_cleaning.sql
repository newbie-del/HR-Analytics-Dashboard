/* ============================================================================
   HR ANALYTICS  |  02 - DATA CLEANING & VALIDATION IN SQL
   ----------------------------------------------------------------------------
   Purpose : Independently verify, in SQL, that the loaded table is clean and
             internally consistent.
   Engine  : MySQL 8.0+
   Run     : mysql -u root -p hr_analytics < "SQL/02_data_cleaning.sql"

   WHY THIS FILE EXISTS
   --------------------
   The heavy cleaning happened in Python (01_data_cleaning.py). Repeating it in
   SQL would be duplicated logic with two places to drift. What SQL does here
   instead is act as an INDEPENDENT GATE on the loaded data:

     - it proves the load did not corrupt or truncate anything
     - it re-checks the quality rules against the database, not the dataframe
     - it demonstrates the cleaning patterns (TRIM, standardisation,
       NULL handling, dedup, outlier detection) on the real table

   Two engines agreeing is evidence. One engine asserting is a claim.

   EVERY CHECK BELOW MUST RETURN ZERO ROWS OR A ZERO COUNT.
   If one fails, the dashboard must not be published until it is explained.
============================================================================ */

USE hr_analytics;


/* ============================================================================
   SECTION 1 - LOAD RECONCILIATION
   ============================================================================
   Business purpose: prove the database holds exactly what the source file
   held. A silently truncated load is the most expensive kind of error because
   every downstream number looks plausible.
*/
SELECT
    COUNT(*)                              AS rows_in_db,
    1470                                  AS rows_expected,
    IF(COUNT(*) = 1470, 'PASS', 'FAIL')   AS row_count_check,
    SUM(attrition_flag)                   AS leavers,
    237                                   AS leavers_expected,
    IF(SUM(attrition_flag) = 237, 'PASS', 'FAIL') AS leaver_check,
    ROUND(SUM(monthly_income), 2)         AS total_payroll,
    9559309.00                            AS payroll_expected,
    IF(ROUND(SUM(monthly_income), 2) = 9559309.00, 'PASS', 'FAIL') AS payroll_check
FROM employees;


/* ============================================================================
   SECTION 2 - COMPLETENESS
   ============================================================================
   Business purpose: confirm no column arrived empty. On this dataset the
   answer is zero everywhere, which is the expected result and worth stating
   rather than assuming.

   NOTE: these columns are declared NOT NULL, so a NULL could not have been
   inserted. The check therefore looks for the values that SLIP PAST a NOT NULL
   constraint - empty strings and zero-as-missing - which is where real
   "missing data" hides in a strongly typed table.
*/
SELECT
    SUM(TRIM(job_role)        = '') AS blank_job_role,
    SUM(TRIM(education_field) = '') AS blank_education_field,
    SUM(monthly_income IS NULL)     AS null_income,
    SUM(age IS NULL)                AS null_age,
    -- Zero-as-missing: legitimate for tenure (a new joiner), never for income.
    SUM(monthly_income = 0)         AS zero_income_INVALID,
    SUM(total_working_years = 0)    AS zero_experience_valid_for_freshers
FROM employees;


/* ============================================================================
   SECTION 3 - DUPLICATES
   ============================================================================
   Business purpose: the grain is one row per employee. If employee_number
   repeated, every headcount and every rate in this project would be wrong.
   The PK makes it impossible, but a NEAR-duplicate (same person loaded twice
   under two IDs) would not be caught by a PK - so that is checked too.
*/
-- 3.1 Exact key duplicates (guaranteed 0 by the primary key)
SELECT COUNT(*) - COUNT(DISTINCT employee_number) AS duplicate_ids
FROM employees;

-- 3.2 Suspicious near-duplicates: identical person-profile on different IDs.
--     Returns rows only if the same human may have been loaded twice.
SELECT
    age, gender, department, job_role, job_level, monthly_income,
    total_working_years, years_at_company,
    COUNT(*)                                        AS profile_count,
    GROUP_CONCAT(employee_number ORDER BY employee_number) AS employee_ids
FROM employees
GROUP BY age, gender, department, job_role, job_level, monthly_income,
         total_working_years, years_at_company
HAVING COUNT(*) > 1
ORDER BY profile_count DESC;


/* ============================================================================
   SECTION 4 - TEXT STANDARDISATION
   ============================================================================
   Business purpose: 'Sales' and 'Sales ' group as two departments and quietly
   split a headcount report in half. ENUM already prevents this for the closed
   sets; the free-text columns still need checking.
*/
-- 4.1 Untrimmed or double-spaced values in the free-text columns
SELECT 'job_role' AS column_name, job_role AS value, COUNT(*) AS n
FROM employees
WHERE job_role <> TRIM(job_role) OR job_role LIKE '%  %'
GROUP BY job_role
UNION ALL
SELECT 'education_field', education_field, COUNT(*)
FROM employees
WHERE education_field <> TRIM(education_field) OR education_field LIKE '%  %'
GROUP BY education_field;

-- 4.2 Full category inventory. Read this to confirm no near-duplicate spellings
--     (e.g. 'Life Sciences' vs 'Life Science') slipped through.
SELECT 'department'      AS dimension, department      AS value, COUNT(*) AS n FROM employees GROUP BY department
UNION ALL
SELECT 'job_role',       job_role,        COUNT(*) FROM employees GROUP BY job_role
UNION ALL
SELECT 'education_field', education_field, COUNT(*) FROM employees GROUP BY education_field
UNION ALL
SELECT 'business_travel', business_travel, COUNT(*) FROM employees GROUP BY business_travel
UNION ALL
SELECT 'marital_status',  marital_status,  COUNT(*) FROM employees GROUP BY marital_status
ORDER BY dimension, n DESC;

-- 4.3 If a future load DOES arrive dirty, this is the standardisation pattern.
--     Left as a SELECT, not an UPDATE - the raw table stays untouched.
SELECT
    job_role                                                   AS raw_value,
    -- TRIM removes edge whitespace; REGEXP_REPLACE collapses internal runs.
    TRIM(REGEXP_REPLACE(job_role, '[[:space:]]+', ' '))        AS standardised,
    -- Proper Case, rebuilt: MySQL has no INITCAP().
    CONCAT(UPPER(LEFT(TRIM(job_role), 1)),
           LOWER(SUBSTRING(TRIM(job_role), 2)))                AS proper_case
FROM employees
GROUP BY job_role
LIMIT 5;


/* ============================================================================
   SECTION 5 - VALIDITY
   ============================================================================
   Business purpose: catch values that are the right TYPE but the wrong VALUE.
   A CHECK constraint blocks these on insert; running it as a query proves the
   constraints are actually doing their job.
*/
SELECT
    SUM(age NOT BETWEEN 18 AND 65)                      AS invalid_age,
    SUM(monthly_income <= 0)                            AS invalid_income,
    SUM(job_satisfaction  NOT BETWEEN 1 AND 4)          AS invalid_job_sat,
    SUM(environment_satisfaction NOT BETWEEN 1 AND 4)   AS invalid_env_sat,
    SUM(work_life_balance NOT BETWEEN 1 AND 4)          AS invalid_wlb,
    SUM(performance_rating NOT BETWEEN 1 AND 4)         AS invalid_perf,
    SUM(education   NOT BETWEEN 1 AND 5)                AS invalid_education,
    SUM(job_level   NOT BETWEEN 1 AND 5)                AS invalid_job_level,
    SUM(stock_option_level NOT BETWEEN 0 AND 3)         AS invalid_stock,
    SUM(percent_salary_hike NOT BETWEEN 0 AND 100)      AS invalid_hike,
    SUM(distance_from_home < 0)                         AS invalid_distance
FROM employees;


/* ============================================================================
   SECTION 6 - CROSS-FIELD LOGIC
   ============================================================================
   Business purpose: THE most important section on a dataset with no nulls.
   These are internal contradictions - each row is individually plausible but
   collectively impossible. No null-check or type-check would ever find them.
*/
SELECT 'years_in_current_role > years_at_company' AS rule_violated, COUNT(*) AS violations
FROM employees WHERE years_in_current_role > years_at_company
UNION ALL
SELECT 'years_since_last_promotion > years_at_company', COUNT(*)
FROM employees WHERE years_since_last_promotion > years_at_company
UNION ALL
SELECT 'years_with_curr_manager > years_at_company', COUNT(*)
FROM employees WHERE years_with_curr_manager > years_at_company
UNION ALL
SELECT 'years_at_company > total_working_years', COUNT(*)
FROM employees WHERE years_at_company > total_working_years
UNION ALL
SELECT 'career started before age 16', COUNT(*)
FROM employees WHERE (age - total_working_years) < 16
UNION ALL
SELECT 'has prior employers but zero total experience', COUNT(*)
FROM employees WHERE num_companies_worked > 1 AND total_working_years = 0;


/* ============================================================================
   SECTION 7 - OUTLIER DETECTION
   ============================================================================
   Business purpose: locate the extremes and decide about them explicitly.
   VERDICT: every outlier here is KEPT. In HR analytics the extremes are
   usually the people the analysis is about - the top earners, the 40-year
   veterans, the employee who has waited 15 years for a promotion. Trimming
   them would delete the signal and leave only the average employee, who
   rarely resigns.
*/
WITH quartiles AS (
    SELECT
        MAX(CASE WHEN pr <= 0.25 THEN monthly_income END) AS q1,
        MAX(CASE WHEN pr <= 0.50 THEN monthly_income END) AS med,
        MAX(CASE WHEN pr <= 0.75 THEN monthly_income END) AS q3
    FROM (
        SELECT monthly_income,
               PERCENT_RANK() OVER (ORDER BY monthly_income) AS pr
        FROM employees
    ) p
)
SELECT
    q1, med, q3,
    ROUND(q3 - q1, 2)                                   AS iqr,
    ROUND(q3 + 1.5 * (q3 - q1), 2)                      AS upper_fence,
    (SELECT COUNT(*) FROM employees e
      WHERE e.monthly_income > q.q3 + 1.5 * (q.q3 - q.q1)) AS high_earners_flagged,
    'KEEP - senior leaders genuinely earn 4x the median' AS verdict
FROM quartiles q;

-- 7.1 The flagged high earners, with context. Note their attrition is LOW,
--     which is itself a finding: pay protects retention at the top.
SELECT
    job_level,
    COUNT(*)                                AS employees,
    ROUND(MIN(monthly_income), 0)           AS min_income,
    ROUND(MAX(monthly_income), 0)           AS max_income,
    ROUND(100 * AVG(attrition_flag), 2)     AS attrition_pct
FROM employees
WHERE monthly_income > 16581       -- the IQR upper fence
GROUP BY job_level
ORDER BY job_level;


/* ============================================================================
   SECTION 8 - GENERATED COLUMN INTEGRITY
   ============================================================================
   Business purpose: the generated columns drive every band in the dashboard.
   If one were mis-defined, the charts would be wrong while every total still
   reconciled - a failure that is almost impossible to spot downstream.
*/
SELECT
    -- Each band must contain only ages consistent with its own label.
    SUM(age_band = '18-25' AND age NOT BETWEEN 18 AND 25)          AS bad_age_band,
    SUM(salary_slab = '<3K' AND monthly_income >= 3000)            AS bad_salary_slab,
    SUM(tenure_band = '0-1 yr' AND years_at_company > 1)           AS bad_tenure_band,
    SUM(attrition_flag <> IF(attrition = 'Yes', 1, 0))             AS bad_attrition_flag,
    SUM(over_time_flag <> IF(over_time = 'Yes', 1, 0))             AS bad_overtime_flag,
    SUM(promotion_overdue <> IF(years_since_last_promotion >= 3, 1, 0)) AS bad_promo_flag
FROM employees;

-- 8.1 Band coverage: every employee must land in exactly one band of each set.
SELECT 'age_band' AS band_set, age_band AS band, COUNT(*) AS n,
       ROUND(100 * COUNT(*) / (SELECT COUNT(*) FROM employees), 2) AS pct
FROM employees GROUP BY age_band
UNION ALL
SELECT 'salary_slab', salary_slab, COUNT(*),
       ROUND(100 * COUNT(*) / (SELECT COUNT(*) FROM employees), 2)
FROM employees GROUP BY salary_slab
UNION ALL
SELECT 'tenure_band', tenure_band, COUNT(*),
       ROUND(100 * COUNT(*) / (SELECT COUNT(*) FROM employees), 2)
FROM employees GROUP BY tenure_band
ORDER BY band_set, n DESC;


/* ============================================================================
   SECTION 9 - REFERENTIAL INTEGRITY against the lookup tables
   ============================================================================
   Business purpose: prove every survey code has a label. An unmatched code
   would silently drop rows from any labelled report using an INNER JOIN.
*/
SELECT
    (SELECT COUNT(*) FROM employees e
      LEFT JOIN satisfaction_scale s ON s.score = e.job_satisfaction
      WHERE s.score IS NULL)                          AS unmatched_job_satisfaction,
    (SELECT COUNT(*) FROM employees e
      LEFT JOIN education_scale ed ON ed.score = e.education
      WHERE ed.score IS NULL)                         AS unmatched_education,
    (SELECT COUNT(*) FROM employees e
      LEFT JOIN worklife_scale w ON w.score = e.work_life_balance
      WHERE w.score IS NULL)                          AS unmatched_worklife,
    (SELECT COUNT(*) FROM employees e
      LEFT JOIN performance_scale p ON p.score = e.performance_rating
      WHERE p.score IS NULL)                          AS unmatched_performance;


/* ============================================================================
   SECTION 10 - FINAL DATA QUALITY SCORECARD
   ============================================================================
   One row, PASS/FAIL per dimension. This is the gate: if any column reads
   FAIL, nothing downstream should be trusted.
*/
SELECT
    IF((SELECT COUNT(*) FROM employees) = 1470, 'PASS', 'FAIL')     AS row_count,
    IF((SELECT COUNT(DISTINCT employee_number) FROM employees) = 1470,
       'PASS', 'FAIL')                                             AS unique_key,
    IF((SELECT SUM(monthly_income <= 0) FROM employees) = 0,
       'PASS', 'FAIL')                                             AS valid_income,
    IF((SELECT SUM(age NOT BETWEEN 18 AND 65) FROM employees) = 0,
       'PASS', 'FAIL')                                             AS valid_age,
    IF((SELECT SUM(years_in_current_role > years_at_company)
        FROM employees) = 0, 'PASS', 'FAIL')                       AS tenure_logic,
    IF((SELECT SUM(job_satisfaction NOT BETWEEN 1 AND 4)
        FROM employees) = 0, 'PASS', 'FAIL')                       AS survey_ranges,
    IF((SELECT SUM(attrition_flag <> IF(attrition='Yes',1,0))
        FROM employees) = 0, 'PASS', 'FAIL')                       AS generated_cols,
    ROUND(100 * (SELECT AVG(attrition_flag) FROM employees), 2)     AS attrition_pct;

/* Next: SQL/03_eda.sql */
