/* ============================================================================
   HR ANALYTICS  |  03 - EXPLORATORY DATA ANALYSIS
   ----------------------------------------------------------------------------
   Purpose : Establish the baseline workforce KPIs — the numbers an HR director
             checks before asking anything more specific.
   Engine  : MySQL 8.0+
   Run     : mysql -u root -p hr_analytics < "SQL/03_eda.sql"

   HOW TO READ THIS FILE
   ---------------------
   Every query states WHY the metric exists and WHAT DECISION it supports. A
   KPI nobody acts on is a vanity metric; if a number here could not change
   somebody's behaviour, it would not be in the file.

   THE ONE NUMBER THAT MATTERS MOST
   --------------------------------
   Company attrition is 16.12%. Every rate in this project is judged against
   it. "Sales is at 20.6%" means nothing until you know the company runs at
   16.1% — the comparison is the insight, not the raw rate.
============================================================================ */

USE hr_analytics;


/* ============================================================================
   SECTION 1 - THE EXECUTIVE KPI BLOCK
   ============================================================================
   Business purpose: one row answering "how is the workforce doing?". This is
   the query behind the dashboard's KPI cards.

   Why each KPI earns its place:
     Total employees      Denominator for everything else.
     Attrition rate       THE headline HR metric; drives the retention budget.
     Retention rate       Same number, framed positively for leadership.
     Avg / median salary  Both, on purpose. The gap between them reveals the
                          pay skew that a single average hides.
     Total payroll        The cost base attrition is measured against.
     Avg age / tenure     Workforce maturity — feeds succession planning.
     Avg satisfaction     The leading indicator; attrition is the lagging one.
                          By the time attrition moves, the damage is done.
     % overtime           The strongest single attrition driver in this data.
     % promotion overdue  Size of the career-stagnation exposure.
*/
SELECT
    COUNT(*)                                            AS total_employees,
    SUM(attrition_flag = 0)                             AS active_employees,
    SUM(attrition_flag)                                 AS leavers,
    ROUND(100 * AVG(attrition_flag), 2)                 AS attrition_rate_pct,
    ROUND(100 * (1 - AVG(attrition_flag)), 2)           AS retention_rate_pct,

    ROUND(AVG(monthly_income), 2)                       AS avg_monthly_salary,
    ROUND(SUM(monthly_income), 2)                       AS total_monthly_payroll,

    ROUND(AVG(age), 1)                                  AS avg_age,
    ROUND(AVG(years_at_company), 2)                     AS avg_years_at_company,
    ROUND(AVG(total_working_years), 2)                  AS avg_total_experience,

    ROUND(AVG(job_satisfaction), 2)                     AS avg_job_satisfaction,
    ROUND(AVG(environment_satisfaction), 2)             AS avg_env_satisfaction,
    ROUND(AVG(work_life_balance), 2)                    AS avg_work_life_balance,
    ROUND(AVG(performance_rating), 2)                   AS avg_performance_rating,

    COUNT(DISTINCT department)                           AS departments,
    COUNT(DISTINCT job_role)                             AS job_roles,
    COUNT(DISTINCT education_field)                      AS education_fields,

    ROUND(100 * AVG(gender = 'Male'), 2)                 AS pct_male,
    ROUND(100 * AVG(gender = 'Female'), 2)               AS pct_female,
    ROUND(100 * AVG(over_time_flag), 2)                  AS pct_overtime,
    ROUND(100 * AVG(promotion_overdue), 2)               AS pct_promotion_overdue
FROM employees;


/* ----------------------------------------------------------------------------
   1.1 Median salary — the honesty check on the average
   ----------------------------------------------------------------------------
   Business purpose: AVG(monthly_income) alone overstates typical pay because
   the distribution is right-skewed by senior leadership. A salary-benchmarking
   conversation built on the mean will mislead. MySQL has no MEDIAN(), so
   PERCENT_RANK() supplies it.
*/
SELECT
    ROUND(AVG(monthly_income), 2)                                  AS mean_salary,
    ROUND(MAX(CASE WHEN pr <= 0.50 THEN monthly_income END), 2)     AS median_salary,
    ROUND(AVG(monthly_income)
        - MAX(CASE WHEN pr <= 0.50 THEN monthly_income END), 2)     AS mean_minus_median,
    ROUND(MAX(CASE WHEN pr <= 0.25 THEN monthly_income END), 2)     AS p25,
    ROUND(MAX(CASE WHEN pr <= 0.75 THEN monthly_income END), 2)     AS p75,
    ROUND(MAX(CASE WHEN pr <= 0.90 THEN monthly_income END), 2)     AS p90
FROM (
    SELECT monthly_income,
           PERCENT_RANK() OVER (ORDER BY monthly_income) AS pr
    FROM employees
) t;
-- Reading it: mean $6,503 vs median $4,919. The mean sits 32% above the
-- median, so "average salary" describes almost nobody. Report the median.


/* ============================================================================
   SECTION 2 - WORKFORCE COMPOSITION
   ============================================================================
   Business purpose: know the shape of the workforce before slicing it. A
   segment holding 4% of headcount cannot support a confident recommendation,
   and knowing that up front prevents over-reading a small group.
*/

-- 2.1 Department
SELECT
    department,
    COUNT(*)                                                    AS headcount,
    ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)            AS pct_of_workforce,
    SUM(attrition_flag)                                         AS leavers,
    ROUND(100 * AVG(attrition_flag), 2)                         AS attrition_pct,
    ROUND(AVG(monthly_income), 2)                               AS avg_salary,
    ROUND(AVG(age), 1)                                          AS avg_age,
    ROUND(AVG(years_at_company), 2)                             AS avg_tenure
FROM employees
GROUP BY department
ORDER BY headcount DESC;

-- 2.2 Job role
SELECT
    job_role,
    department,
    COUNT(*)                                                    AS headcount,
    ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)            AS pct_of_workforce,
    ROUND(100 * AVG(attrition_flag), 2)                         AS attrition_pct,
    ROUND(AVG(monthly_income), 2)                               AS avg_salary,
    ROUND(AVG(job_level), 2)                                    AS avg_job_level
FROM employees
GROUP BY job_role, department
ORDER BY headcount DESC;

-- 2.3 Gender ratio, overall and by department
-- Business purpose: diversity reporting, and a check on whether attrition
-- differs by gender — a legally and ethically sensitive question that should
-- be answered with data rather than assumption.
SELECT
    gender,
    COUNT(*)                                                    AS headcount,
    ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)            AS pct_of_workforce,
    ROUND(100 * AVG(attrition_flag), 2)                         AS attrition_pct,
    ROUND(AVG(monthly_income), 2)                               AS avg_salary,
    ROUND(AVG(job_level), 2)                                    AS avg_job_level
FROM employees
GROUP BY gender;

SELECT
    department,
    SUM(gender = 'Male')                                        AS male,
    SUM(gender = 'Female')                                      AS female,
    ROUND(100 * AVG(gender = 'Female'), 2)                       AS pct_female,
    ROUND(AVG(CASE WHEN gender = 'Male'   THEN monthly_income END), 2) AS avg_salary_male,
    ROUND(AVG(CASE WHEN gender = 'Female' THEN monthly_income END), 2) AS avg_salary_female
FROM employees
GROUP BY department
ORDER BY department;
-- CAUTION on the pay columns: a raw gender pay comparison is NOT a pay-equity
-- finding. It is confounded by job level and role mix. The controlled version
-- is in 04_business_analysis.sql (Q31).

-- 2.4 Education distribution
SELECT
    es.label                                                    AS education_level,
    COUNT(*)                                                    AS headcount,
    ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)            AS pct_of_workforce,
    ROUND(100 * AVG(e.attrition_flag), 2)                       AS attrition_pct,
    ROUND(AVG(e.monthly_income), 2)                             AS avg_salary
FROM employees e
JOIN education_scale es ON es.score = e.education
GROUP BY es.score, es.label
ORDER BY es.score;

-- 2.5 Education field
SELECT
    education_field,
    COUNT(*)                                                    AS headcount,
    ROUND(100 * AVG(attrition_flag), 2)                         AS attrition_pct,
    ROUND(AVG(monthly_income), 2)                               AS avg_salary,
    IF(COUNT(*) < 30, 'SMALL BASE - directional only', '')      AS caveat
FROM employees
GROUP BY education_field
ORDER BY attrition_pct DESC;

-- 2.6 Age and tenure profile
SELECT
    age_band,
    COUNT(*)                                                    AS headcount,
    ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)            AS pct_of_workforce,
    ROUND(100 * AVG(attrition_flag), 2)                         AS attrition_pct,
    ROUND(AVG(monthly_income), 2)                               AS avg_salary,
    ROUND(AVG(years_at_company), 2)                             AS avg_tenure
FROM employees
GROUP BY age_band
ORDER BY age_band;

SELECT
    tenure_band,
    COUNT(*)                                                    AS headcount,
    ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)            AS pct_of_workforce,
    ROUND(100 * AVG(attrition_flag), 2)                         AS attrition_pct
FROM employees
GROUP BY tenure_band
ORDER BY FIELD(tenure_band, '0-1 yr','2-3 yrs','4-5 yrs','6-10 yrs','10+ yrs');


/* ============================================================================
   SECTION 3 - DISTRIBUTIONS
   ============================================================================
   Business purpose: averages hide shape. These expose it.
*/

-- 3.1 Salary distribution
-- Business purpose: pay-band design and budget planning. Shows how much of the
-- workforce sits in each band and how attrition varies across them.
SELECT
    salary_slab,
    COUNT(*)                                                    AS headcount,
    ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)            AS pct_of_workforce,
    ROUND(SUM(monthly_income), 2)                               AS band_payroll,
    ROUND(100 * SUM(monthly_income) / SUM(SUM(monthly_income)) OVER (), 2)
                                                                AS pct_of_payroll,
    ROUND(100 * AVG(attrition_flag), 2)                         AS attrition_pct
FROM employees
GROUP BY salary_slab
ORDER BY FIELD(salary_slab, '<3K','3K-6K','6K-10K','10K-15K','15K+');

-- 3.2 Satisfaction score distributions, all four surveys side by side
-- Business purpose: satisfaction is the LEADING indicator. Attrition is what
-- happens after satisfaction has already fallen, so this is where an
-- intervention still has time to work.
SELECT 'Job Satisfaction' AS survey, s.label AS score, COUNT(*) AS headcount,
       ROUND(100 * COUNT(*) / (SELECT COUNT(*) FROM employees), 2) AS pct,
       ROUND(100 * AVG(e.attrition_flag), 2)                    AS attrition_pct
FROM employees e JOIN satisfaction_scale s ON s.score = e.job_satisfaction
GROUP BY s.score, s.label
UNION ALL
SELECT 'Environment Satisfaction', s.label, COUNT(*),
       ROUND(100 * COUNT(*) / (SELECT COUNT(*) FROM employees), 2),
       ROUND(100 * AVG(e.attrition_flag), 2)
FROM employees e JOIN satisfaction_scale s ON s.score = e.environment_satisfaction
GROUP BY s.score, s.label
UNION ALL
SELECT 'Relationship Satisfaction', s.label, COUNT(*),
       ROUND(100 * COUNT(*) / (SELECT COUNT(*) FROM employees), 2),
       ROUND(100 * AVG(e.attrition_flag), 2)
FROM employees e JOIN satisfaction_scale s ON s.score = e.relationship_satisfaction
GROUP BY s.score, s.label
UNION ALL
SELECT 'Job Involvement', s.label, COUNT(*),
       ROUND(100 * COUNT(*) / (SELECT COUNT(*) FROM employees), 2),
       ROUND(100 * AVG(e.attrition_flag), 2)
FROM employees e JOIN satisfaction_scale s ON s.score = e.job_involvement
GROUP BY s.score, s.label
UNION ALL
SELECT 'Work-Life Balance', w.label, COUNT(*),
       ROUND(100 * COUNT(*) / (SELECT COUNT(*) FROM employees), 2),
       ROUND(100 * AVG(e.attrition_flag), 2)
FROM employees e JOIN worklife_scale w ON w.score = e.work_life_balance
GROUP BY w.score, w.label
ORDER BY survey, score;

-- 3.3 Performance rating distribution
-- Business purpose: sense-check the appraisal process itself. If nobody scores
-- 1 or 2, the rating scale is not discriminating and cannot support pay or
-- promotion decisions.
SELECT
    p.label                                                     AS performance_rating,
    COUNT(*)                                                    AS headcount,
    ROUND(100 * COUNT(*) / (SELECT COUNT(*) FROM employees), 2) AS pct_of_workforce,
    ROUND(100 * AVG(e.attrition_flag), 2)                       AS attrition_pct,
    ROUND(AVG(e.monthly_income), 2)                             AS avg_salary,
    ROUND(AVG(e.percent_salary_hike), 2)                        AS avg_salary_hike_pct
FROM employees e
JOIN performance_scale p ON p.score = e.performance_rating
GROUP BY p.score, p.label
ORDER BY p.score;
-- Finding to expect: only ratings 3 and 4 are used. Two-thirds of the scale is
-- unused, which means performance data cannot differentiate anybody. That is a
-- finding about the HR PROCESS, not about the employees.


/* ============================================================================
   SECTION 4 - FIRST LOOK AT ATTRITION
   ============================================================================
   Business purpose: rank drivers by LIFT, not by count. The biggest department
   always contributes the most leavers — that is arithmetic, not insight. Lift
   answers the real question: "is this group unusually risky?"
*/
WITH baseline AS (
    SELECT AVG(attrition_flag) AS base_rate FROM employees
)
SELECT
    'Overtime = Yes'                                     AS segment,
    COUNT(*)                                             AS headcount,
    SUM(e.attrition_flag)                                AS leavers,
    ROUND(100 * AVG(e.attrition_flag), 2)                AS attrition_pct,
    ROUND(AVG(e.attrition_flag) / b.base_rate, 2)        AS lift_vs_baseline
FROM employees e CROSS JOIN baseline b
WHERE e.over_time = 'Yes'
GROUP BY b.base_rate

UNION ALL
SELECT 'Job satisfaction = Low', COUNT(*), SUM(e.attrition_flag),
       ROUND(100 * AVG(e.attrition_flag), 2),
       ROUND(AVG(e.attrition_flag) / b.base_rate, 2)
FROM employees e CROSS JOIN baseline b WHERE e.job_satisfaction = 1 GROUP BY b.base_rate

UNION ALL
SELECT 'Tenure 0-1 year', COUNT(*), SUM(e.attrition_flag),
       ROUND(100 * AVG(e.attrition_flag), 2),
       ROUND(AVG(e.attrition_flag) / b.base_rate, 2)
FROM employees e CROSS JOIN baseline b WHERE e.years_at_company <= 1 GROUP BY b.base_rate

UNION ALL
SELECT 'Age 18-25', COUNT(*), SUM(e.attrition_flag),
       ROUND(100 * AVG(e.attrition_flag), 2),
       ROUND(AVG(e.attrition_flag) / b.base_rate, 2)
FROM employees e CROSS JOIN baseline b WHERE e.age <= 25 GROUP BY b.base_rate

UNION ALL
SELECT 'Travel frequently', COUNT(*), SUM(e.attrition_flag),
       ROUND(100 * AVG(e.attrition_flag), 2),
       ROUND(AVG(e.attrition_flag) / b.base_rate, 2)
FROM employees e CROSS JOIN baseline b
WHERE e.business_travel = 'Travel Frequently' GROUP BY b.base_rate

UNION ALL
SELECT 'No stock options', COUNT(*), SUM(e.attrition_flag),
       ROUND(100 * AVG(e.attrition_flag), 2),
       ROUND(AVG(e.attrition_flag) / b.base_rate, 2)
FROM employees e CROSS JOIN baseline b WHERE e.stock_option_level = 0 GROUP BY b.base_rate

UNION ALL
SELECT 'Single', COUNT(*), SUM(e.attrition_flag),
       ROUND(100 * AVG(e.attrition_flag), 2),
       ROUND(AVG(e.attrition_flag) / b.base_rate, 2)
FROM employees e CROSS JOIN baseline b WHERE e.marital_status = 'Single' GROUP BY b.base_rate

UNION ALL
SELECT 'Job level 1 (junior)', COUNT(*), SUM(e.attrition_flag),
       ROUND(100 * AVG(e.attrition_flag), 2),
       ROUND(AVG(e.attrition_flag) / b.base_rate, 2)
FROM employees e CROSS JOIN baseline b WHERE e.job_level = 1 GROUP BY b.base_rate

ORDER BY lift_vs_baseline DESC;
-- Note: these segments OVERLAP. A single 24-year-old on overtime in their
-- first year appears in three rows. Lift is descriptive, not a controlled
-- effect estimate, and the rows must not be added together.


/* ============================================================================
   SECTION 5 - DATA CAVEATS CARRIED INTO ANALYSIS
   ============================================================================
   Business purpose: state the limits on the record. Anyone reading the outputs
   is entitled to know what the data cannot answer.
*/
SELECT
    COUNT(*)                                            AS total_employees,
    'Point-in-time snapshot'                            AS data_type,
    'No hire or termination dates exist'                 AS time_limitation,
    'Hiring trend and time-to-attrition cannot be computed' AS consequence,
    ROUND(100 * AVG(attrition_flag), 2)                 AS attrition_pct,
    '16% minority class - accuracy is a useless model metric here' AS modelling_note,
    'Survey scores are self-reported at an unknown point vs exit' AS survey_caveat
FROM employees;

/* Next: SQL/04_business_analysis.sql */
