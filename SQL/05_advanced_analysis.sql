/* ============================================================================
   HR ANALYTICS  |  05 - ADVANCED ANALYSIS
   ----------------------------------------------------------------------------
   Purpose : Advanced SQL applied to real HR decisions, plus the reusable views
             that feed the Excel dashboard.
   Engine  : MySQL 8.0+
   Run     : mysql -u root -p hr_analytics < "SQL/05_advanced_analysis.sql"

   TECHNIQUES DEMONSTRATED
     CASE WHEN ................. A1, A2, A8
     CTE (single + chained) .... A1, A3, A4, A6, A7
     Recursive CTE ............. A11
     ROW_NUMBER() .............. A2, A3
     RANK() / DENSE_RANK() ..... A3
     LAG() / LEAD() ............ A5
     Running total ............. A4
     Moving average ............ A5
     Percent contribution ...... A4
     NTILE() ................... A2
     PERCENT_RANK / CUME_DIST .. A2
     FIRST_VALUE / LAST_VALUE .. A7
     Scalar / derived subquery .. A6
     Correlated subquery ....... A6
     EXISTS / NOT EXISTS ....... A9
     Self-join ................. A8
     Views (5) ................. A10
     Stored procedure .......... A12
     Query tuning / EXPLAIN .... A13

   Each technique is here because it is the clearest way to answer the business
   question above it - not to tick a box.
============================================================================ */

USE hr_analytics;

SET @baseline := (SELECT AVG(attrition_flag) FROM employees);


/* ============================================================================
   A1. WORKFORCE SEGMENTATION - a 2x2 that produces an owner and an action
   ----------------------------------------------------------------------------
   Business question: which employees do we protect, fix, develop, or manage
   out?
   Why it matters: an HR director cannot act on a list of 1,470 people.
   Segmenting on performance x risk turns data into four named workstreams.
   Technique: chained CTEs + CASE WHEN across two dimensions.
============================================================================ */
WITH scored AS (
    SELECT
        employee_number, department, job_role, monthly_income,
        performance_rating, attrition_flag,
        (over_time_flag
         + (job_satisfaction <= 2)
         + (work_life_balance <= 2)
         + promotion_overdue
         + (stock_option_level = 0)) AS risk_score
    FROM employees
),
segmented AS (
    SELECT *,
        CASE
            WHEN performance_rating >= 4 AND risk_score >= 3
                 THEN '1. CRITICAL - high performer at high risk'
            WHEN performance_rating >= 4 AND risk_score <  3
                 THEN '2. PROTECT - high performer, stable'
            WHEN performance_rating <  4 AND risk_score >= 3
                 THEN '3. AT RISK - solid performer, high risk'
            ELSE      '4. STABLE - solid performer, low risk'
        END AS segment,
        CASE
            WHEN performance_rating >= 4 AND risk_score >= 3
                 THEN 'Manager conversation this week. Most expensive loss possible.'
            WHEN performance_rating >= 4 AND risk_score <  3
                 THEN 'Succession-plan candidate. Keep the conditions that work.'
            WHEN performance_rating <  4 AND risk_score >= 3
                 THEN 'Remove one risk factor - usually overtime. Cheapest win.'
            ELSE      'No action. Monitor at the next review cycle.'
        END AS recommended_action
    FROM scored
)
SELECT
    segment,
    COUNT(*)                                             AS employees,
    ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)     AS pct_of_workforce,
    SUM(attrition_flag)                                  AS already_left,
    ROUND(100 * AVG(attrition_flag), 2)                  AS attrition_pct,
    ROUND(AVG(monthly_income), 2)                        AS avg_salary,
    ROUND(SUM(CASE WHEN attrition_flag = 0 THEN monthly_income END), 2)
                                                         AS payroll_at_stake,
    recommended_action
FROM segmented
GROUP BY segment, recommended_action
ORDER BY segment;


/* ============================================================================
   A2. DEPARTMENT SCORECARD with quartiles and percentiles
   ----------------------------------------------------------------------------
   Business question: how does each department rank across every HR metric at
   once?
   Why it matters: a department can look fine on attrition while sitting last
   on satisfaction - which is next year's attrition. One ranking hides that.
   Technique: NTILE(4), PERCENT_RANK(), CUME_DIST(), CASE WHEN.
============================================================================ */
WITH dept_metrics AS (
    SELECT
        department,
        COUNT(*)                        AS headcount,
        AVG(attrition_flag)             AS attrition_rate,
        AVG(monthly_income)             AS avg_salary,
        AVG(job_satisfaction)           AS avg_satisfaction,
        AVG(work_life_balance)          AS avg_wlb,
        AVG(over_time_flag)             AS pct_overtime,
        AVG(promotion_overdue)          AS pct_promo_overdue,
        AVG(years_at_company)           AS avg_tenure
    FROM employees
    GROUP BY department
)
SELECT
    department,
    headcount,
    ROUND(100 * attrition_rate, 2)                            AS attrition_pct,
    ROUND(attrition_rate / @baseline, 2)                      AS lift_vs_company,
    RANK()   OVER (ORDER BY attrition_rate DESC)              AS attrition_rank,
    NTILE(3) OVER (ORDER BY attrition_rate DESC)              AS attrition_tercile,
    ROUND(100 * PERCENT_RANK() OVER (ORDER BY attrition_rate), 1)
                                                              AS attrition_percentile,
    ROUND(100 * CUME_DIST() OVER (ORDER BY attrition_rate), 1) AS cumulative_dist,
    ROUND(avg_salary, 2)                                      AS avg_salary,
    RANK() OVER (ORDER BY avg_salary DESC)                    AS salary_rank,
    ROUND(avg_satisfaction, 2)                                AS avg_satisfaction,
    RANK() OVER (ORDER BY avg_satisfaction DESC)              AS satisfaction_rank,
    ROUND(100 * pct_overtime, 2)                              AS pct_overtime,
    -- Composite verdict: a department in trouble usually fails on more than
    -- one axis, and the combination points at the cause.
    CASE
        WHEN attrition_rate > @baseline AND avg_satisfaction <
             (SELECT AVG(job_satisfaction) FROM employees)
             THEN 'URGENT - high attrition AND low satisfaction'
        WHEN attrition_rate > @baseline
             THEN 'High attrition but satisfaction is fine - check pay and workload'
        WHEN avg_satisfaction < (SELECT AVG(job_satisfaction) FROM employees)
             THEN 'WARNING - satisfaction lags; attrition will follow'
        ELSE 'Healthy'
    END                                                       AS verdict
FROM dept_metrics
ORDER BY attrition_rate DESC;


/* ============================================================================
   A3. THREE RANKING FUNCTIONS SIDE BY SIDE
   ----------------------------------------------------------------------------
   Business question: what is the definitive worst-3 job roles by attrition?
   Why it matters: with ties, ROW_NUMBER picks an arbitrary winner, RANK skips
   numbers and DENSE_RANK does not. Quietly using the wrong one changes a
   "top 3 priority list" - and that list spends real budget.
============================================================================ */
WITH role_stats AS (
    SELECT
        job_role,
        department,
        COUNT(*)            AS headcount,
        AVG(attrition_flag) AS attrition_rate,
        SUM(attrition_flag) AS leavers
    FROM employees
    GROUP BY job_role, department
)
SELECT
    job_role,
    department,
    headcount,
    leavers,
    ROUND(100 * attrition_rate, 2)                                  AS attrition_pct,
    ROW_NUMBER() OVER (ORDER BY attrition_rate DESC)                AS row_number_rank,
    RANK()       OVER (ORDER BY attrition_rate DESC)                AS rank_with_gaps,
    DENSE_RANK() OVER (ORDER BY attrition_rate DESC)                AS dense_rank_no_gaps,
    -- Rank within department, which is what an HRBP owning one department needs
    RANK() OVER (PARTITION BY department ORDER BY attrition_rate DESC)
                                                                    AS rank_in_department,
    NTILE(4) OVER (ORDER BY attrition_rate DESC)                    AS risk_quartile
FROM role_stats
ORDER BY attrition_rate DESC;


/* ============================================================================
   A4. RUNNING TOTAL & PERCENT CONTRIBUTION - the Pareto of attrition
   ----------------------------------------------------------------------------
   Business question: how few roles must we fix to address most of our
   attrition?
   Why it matters: turns "improve retention" into "fix these 3 roles and you
   have addressed 60% of all leavers". That is a plan with a scope.
   Technique: SUM() OVER with an explicit frame + percent contribution.
============================================================================ */
WITH role_leavers AS (
    SELECT job_role, COUNT(*) AS headcount, SUM(attrition_flag) AS leavers
    FROM employees
    GROUP BY job_role
),
cumulative AS (
    SELECT
        job_role,
        headcount,
        leavers,
        ROW_NUMBER() OVER (ORDER BY leavers DESC)                        AS rank_no,
        SUM(leavers) OVER (ORDER BY leavers DESC
                           ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
                                                                         AS running_leavers,
        SUM(leavers) OVER ()                                             AS total_leavers
    FROM role_leavers
)
SELECT
    rank_no,
    job_role,
    headcount,
    leavers,
    ROUND(100 * leavers / total_leavers, 2)                     AS pct_of_all_leavers,
    running_leavers,
    ROUND(100 * running_leavers / total_leavers, 2)             AS cumulative_pct,
    CASE
        WHEN 100 * running_leavers / total_leavers <= 60 THEN 'FOCUS - fix these first'
        WHEN 100 * running_leavers / total_leavers <= 85 THEN 'Secondary'
        ELSE                                                 'Long tail - monitor only'
    END                                                         AS priority_tier
FROM cumulative
ORDER BY rank_no;


/* ============================================================================
   A5. LAG, LEAD AND MOVING AVERAGE across the tenure curve
   ----------------------------------------------------------------------------
   Business question: at which tenure year does attrition risk drop off, and
   how steep is the fall?
   Why it matters: it dates the retention "danger window" precisely, so
   onboarding and check-in programmes can be scheduled where they pay off.

   NOTE ON METHOD: this dataset has no hire dates, so there is no real time
   series. Tenure year is used as the ordered axis instead. LAG/LEAD therefore
   compare ADJACENT TENURE COHORTS, not the same people over time - a
   cross-sectional read, and calling it a trend would be wrong.
============================================================================ */
WITH tenure_curve AS (
    SELECT
        years_at_company                AS tenure_year,
        COUNT(*)                        AS headcount,
        SUM(attrition_flag)             AS leavers,
        AVG(attrition_flag)             AS attrition_rate
    FROM employees
    GROUP BY years_at_company
    HAVING COUNT(*) >= 10               -- suppress the noisy tail
)
SELECT
    tenure_year,
    headcount,
    ROUND(100 * attrition_rate, 2)                              AS attrition_pct,

    -- Backward look
    ROUND(100 * LAG(attrition_rate) OVER w, 2)                  AS prev_year_pct,
    ROUND(100 * (attrition_rate - LAG(attrition_rate) OVER w), 2) AS change_vs_prev,

    -- Forward look
    ROUND(100 * LEAD(attrition_rate) OVER w, 2)                 AS next_year_pct,

    -- Smoothed trend
    ROUND(100 * AVG(attrition_rate) OVER (ORDER BY tenure_year
              ROWS BETWEEN 1 PRECEDING AND 1 FOLLOWING), 2)     AS moving_avg_3yr,

    CASE
        WHEN attrition_rate > 2 * @baseline THEN 'DANGER ZONE - 2x company rate'
        WHEN attrition_rate > @baseline     THEN 'Above company rate'
        ELSE                                     'Below company rate - safe'
    END                                                         AS risk_zone
FROM tenure_curve
WINDOW w AS (ORDER BY tenure_year)
ORDER BY tenure_year;


/* ============================================================================
   A6. SUBQUERIES: scalar, derived and correlated
   ----------------------------------------------------------------------------
   Business question: which employees earn below the average for their OWN role?
   Why it matters: comparing a Sales Rep's salary to a Research Director's
   proves nothing. The fair benchmark is the same job title - and a correlated
   subquery recomputes that benchmark for each row.
============================================================================ */
SELECT
    e.employee_number,
    e.department,
    e.job_role,
    e.job_level,
    e.monthly_income,

    -- Correlated subquery: re-evaluated per row against the employee's own role
    ROUND((SELECT AVG(e2.monthly_income)
           FROM employees e2
           WHERE e2.job_role = e.job_role
             AND e2.job_level = e.job_level), 2)              AS role_level_avg,

    ROUND(100 * (e.monthly_income
          / NULLIF((SELECT AVG(e2.monthly_income)
                    FROM employees e2
                    WHERE e2.job_role = e.job_role
                      AND e2.job_level = e.job_level), 0) - 1), 1)
                                                              AS pct_vs_role_peers,

    -- Scalar subquery: the company-wide benchmark, constant on every row
    (SELECT ROUND(AVG(monthly_income), 2) FROM employees)      AS company_avg,

    e.performance_rating,
    e.years_at_company,
    e.attrition                                                AS has_left
FROM employees e
WHERE e.attrition_flag = 0                     -- current employees only
  AND e.performance_rating >= 3
  -- Underpaid by more than 15% against direct peers
  AND e.monthly_income < 0.85 * (SELECT AVG(e2.monthly_income)
                                 FROM employees e2
                                 WHERE e2.job_role = e.job_role
                                   AND e2.job_level = e.job_level)
ORDER BY pct_vs_role_peers ASC
LIMIT 25;
-- Performance note: a correlated subquery re-executes per outer row. Fine at
-- 1,470 rows; at a million, the window-function form in A7 is the right shape.


/* ============================================================================
   A7. FIRST_VALUE / LAST_VALUE - pay spread inside each role
   ----------------------------------------------------------------------------
   Business question: how wide is the pay range within a single job role, and
   is the spread justified?
   Why it matters: a 4x internal spread in one role is either a seniority
   ladder working correctly or a pay-equity problem. Either way, leadership
   should know it exists.
============================================================================ */
WITH role_pay AS (
    SELECT
        job_role,
        employee_number,
        monthly_income,
        job_level,
        attrition_flag,
        FIRST_VALUE(monthly_income) OVER w                     AS lowest_paid,
        LAST_VALUE(monthly_income)  OVER w                     AS highest_paid,
        AVG(monthly_income) OVER (PARTITION BY job_role)       AS role_avg
    FROM employees
    WINDOW w AS (PARTITION BY job_role ORDER BY monthly_income
                 ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING)
    -- The explicit frame is essential. With the default frame
    -- (UNBOUNDED PRECEDING TO CURRENT ROW), LAST_VALUE returns the CURRENT row
    -- rather than the partition's last - one of the most common and most
    -- silent window-function bugs.
)
SELECT
    job_role,
    COUNT(*)                                                   AS headcount,
    ROUND(MIN(lowest_paid), 2)                                 AS lowest_paid,
    ROUND(MAX(highest_paid), 2)                                AS highest_paid,
    ROUND(AVG(role_avg), 2)                                    AS role_avg,
    ROUND(MAX(highest_paid) / NULLIF(MIN(lowest_paid), 0), 1)  AS pay_spread_ratio,
    ROUND(100 * AVG(attrition_flag), 2)                        AS attrition_pct,
    CASE
        WHEN MAX(highest_paid) / NULLIF(MIN(lowest_paid), 0) > 4
             THEN 'Very wide - verify it maps to job level'
        WHEN MAX(highest_paid) / NULLIF(MIN(lowest_paid), 0) > 2.5
             THEN 'Wide - normal for a multi-level role'
        ELSE 'Narrow - compressed band, weak promotion incentive'
    END                                                        AS assessment
FROM role_pay
GROUP BY job_role
ORDER BY pay_spread_ratio DESC;


/* ============================================================================
   A8. SELF-JOIN - matched-pair comparison
   ----------------------------------------------------------------------------
   Business question: take two employees in the same role at the same level -
   one on overtime, one not. How different is their outcome?
   Why it matters: this is the closest thing to a controlled experiment the
   data allows. Same role, same level, similar tenure: the main difference is
   overtime, which strengthens the case that overtime is doing the damage.
============================================================================ */
SELECT
    a.job_role,
    a.job_level,
    COUNT(*)                                                   AS matched_pairs,
    ROUND(AVG(a.monthly_income), 2)                            AS avg_salary_overtime,
    ROUND(AVG(b.monthly_income), 2)                            AS avg_salary_no_overtime,
    ROUND(100 * AVG(a.attrition_flag), 2)                      AS attrition_overtime,
    ROUND(100 * AVG(b.attrition_flag), 2)                      AS attrition_no_overtime,
    ROUND(100 * (AVG(a.attrition_flag) - AVG(b.attrition_flag)), 2)
                                                               AS attrition_gap_pts
FROM employees a
JOIN employees b
  ON a.job_role  = b.job_role            -- same role
 AND a.job_level = b.job_level           -- same seniority
 AND ABS(a.years_at_company - b.years_at_company) <= 1   -- similar tenure
 AND a.over_time = 'Yes'                 -- a works overtime
 AND b.over_time = 'No'                  -- b does not
GROUP BY a.job_role, a.job_level
HAVING matched_pairs >= 20
ORDER BY attrition_gap_pts DESC;
-- Still not causal: employees on overtime may differ in unobserved ways
-- (a struggling team, a demanding client). It does rule out role, level and
-- tenure as the explanation, which is a meaningful narrowing.


/* ============================================================================
   A9. EXISTS / NOT EXISTS - coverage gaps in retention practice
   ----------------------------------------------------------------------------
   Business question: which high performers have NO retention mechanism at all?
   Why it matters: the cheapest retention win is extending something that
   already works to someone who currently has none of it.
============================================================================ */
-- 9.1 High performers with no stock options and no recent promotion:
--     no financial and no career retention hook.
SELECT
    e.employee_number,
    e.department,
    e.job_role,
    e.job_level,
    e.monthly_income,
    e.years_at_company,
    e.years_since_last_promotion,
    e.stock_option_level,
    e.performance_rating,
    'No stock options AND no recent promotion' AS gap
FROM employees e
WHERE e.attrition_flag = 0
  AND e.performance_rating >= 3
  AND e.stock_option_level = 0
  AND NOT EXISTS (
      -- No promotion in the last 2 years
      SELECT 1 FROM employees x
      WHERE x.employee_number = e.employee_number
        AND x.years_since_last_promotion <= 2
  )
ORDER BY e.monthly_income DESC
LIMIT 20;

-- 9.2 Roles where EVERY employee on overtime has already left.
--     A total wipe-out in a role is a structural problem, not bad luck.
SELECT
    e.job_role,
    e.job_level,
    COUNT(*)                                        AS overtime_employees,
    SUM(e.attrition_flag)                           AS left_company,
    ROUND(100 * AVG(e.attrition_flag), 2)           AS attrition_pct
FROM employees e
WHERE e.over_time = 'Yes'
  AND NOT EXISTS (
      -- No overtime employee in this same role+level stayed
      SELECT 1 FROM employees s
      WHERE s.job_role = e.job_role
        AND s.job_level = e.job_level
        AND s.over_time = 'Yes'
        AND s.attrition_flag = 0
  )
GROUP BY e.job_role, e.job_level
ORDER BY overtime_employees DESC;


/* ============================================================================
   A10. VIEWS - the reusable reporting layer
   ----------------------------------------------------------------------------
   Why views: the dashboard, and any future BI tool, must not embed business
   logic. Defining "attrition rate" and "risk score" once means every consumer
   returns the same number. Without this, two reports drift apart and the
   meeting opens with "whose figure is right?" instead of a decision.
============================================================================ */

-- V1: Department scorecard - powers the dashboard's department charts.
CREATE OR REPLACE VIEW vw_department_scorecard AS
SELECT
    department,
    COUNT(*)                                            AS headcount,
    SUM(attrition_flag)                                 AS leavers,
    ROUND(100 * AVG(attrition_flag), 2)                 AS attrition_pct,
    ROUND(AVG(attrition_flag)
        / (SELECT AVG(attrition_flag) FROM employees), 2) AS lift_vs_company,
    ROUND(AVG(monthly_income), 2)                       AS avg_salary,
    ROUND(SUM(monthly_income), 2)                       AS total_payroll,
    ROUND(AVG(age), 1)                                  AS avg_age,
    ROUND(AVG(years_at_company), 2)                     AS avg_tenure,
    ROUND(AVG(job_satisfaction), 2)                     AS avg_job_satisfaction,
    ROUND(AVG(work_life_balance), 2)                    AS avg_work_life_balance,
    ROUND(100 * AVG(over_time_flag), 2)                 AS pct_overtime,
    ROUND(100 * AVG(promotion_overdue), 2)              AS pct_promotion_overdue,
    ROUND(AVG(performance_rating), 2)                   AS avg_performance
FROM employees
GROUP BY department;

-- V2: Attrition driver summary - one row per segment, every dimension stacked.
--     This is the view the dashboard's driver chart reads.
CREATE OR REPLACE VIEW vw_attrition_drivers AS
SELECT 'Overtime'         AS dimension, over_time      AS segment,
       COUNT(*) AS headcount, SUM(attrition_flag) AS leavers,
       ROUND(100 * AVG(attrition_flag), 2) AS attrition_pct
FROM employees GROUP BY over_time
UNION ALL
SELECT 'Age Band', age_band, COUNT(*), SUM(attrition_flag),
       ROUND(100 * AVG(attrition_flag), 2)
FROM employees GROUP BY age_band
UNION ALL
SELECT 'Tenure Band', tenure_band, COUNT(*), SUM(attrition_flag),
       ROUND(100 * AVG(attrition_flag), 2)
FROM employees GROUP BY tenure_band
UNION ALL
SELECT 'Salary Band', salary_slab, COUNT(*), SUM(attrition_flag),
       ROUND(100 * AVG(attrition_flag), 2)
FROM employees GROUP BY salary_slab
UNION ALL
SELECT 'Business Travel', business_travel, COUNT(*), SUM(attrition_flag),
       ROUND(100 * AVG(attrition_flag), 2)
FROM employees GROUP BY business_travel
UNION ALL
SELECT 'Marital Status', marital_status, COUNT(*), SUM(attrition_flag),
       ROUND(100 * AVG(attrition_flag), 2)
FROM employees GROUP BY marital_status
UNION ALL
SELECT 'Gender', gender, COUNT(*), SUM(attrition_flag),
       ROUND(100 * AVG(attrition_flag), 2)
FROM employees GROUP BY gender
UNION ALL
SELECT 'Job Satisfaction', CAST(job_satisfaction AS CHAR), COUNT(*),
       SUM(attrition_flag), ROUND(100 * AVG(attrition_flag), 2)
FROM employees GROUP BY job_satisfaction
UNION ALL
SELECT 'Stock Option Level', CAST(stock_option_level AS CHAR), COUNT(*),
       SUM(attrition_flag), ROUND(100 * AVG(attrition_flag), 2)
FROM employees GROUP BY stock_option_level;

-- V3: Employee risk register - the operational view HRBPs work from.
CREATE OR REPLACE VIEW vw_employee_risk AS
SELECT
    employee_number,
    department,
    job_role,
    job_level,
    age,
    gender,
    monthly_income,
    years_at_company,
    years_since_last_promotion,
    over_time,
    job_satisfaction,
    work_life_balance,
    environment_satisfaction,
    stock_option_level,
    performance_rating,
    attrition,
    (over_time_flag
     + (job_satisfaction <= 2)
     + (environment_satisfaction <= 2)
     + (work_life_balance <= 2)
     + (years_at_company <= 1)
     + (stock_option_level = 0)
     + (business_travel = 'Travel Frequently')
     + promotion_overdue
     + (monthly_income < 3000))                          AS risk_score,
    CONCAT_WS(', ',
        IF(over_time = 'Yes',                     'overtime', NULL),
        IF(job_satisfaction <= 2,                 'low job satisfaction', NULL),
        IF(environment_satisfaction <= 2,         'poor environment', NULL),
        IF(work_life_balance <= 2,                'poor work-life balance', NULL),
        IF(years_at_company <= 1,                 'first year', NULL),
        IF(stock_option_level = 0,                'no stock options', NULL),
        IF(business_travel = 'Travel Frequently', 'frequent travel', NULL),
        IF(promotion_overdue = 1,                 'promotion overdue', NULL),
        IF(monthly_income < 3000,                 'low salary band', NULL)
    )                                                    AS risk_factors
FROM employees;

-- V4: Compensation benchmark - pay position within role and level.
CREATE OR REPLACE VIEW vw_compensation_benchmark AS
SELECT
    e.employee_number,
    e.department,
    e.job_role,
    e.job_level,
    e.gender,
    e.monthly_income,
    ROUND(r.role_level_avg, 2)                           AS role_level_avg,
    ROUND(100 * (e.monthly_income / NULLIF(r.role_level_avg, 0) - 1), 1)
                                                         AS pct_vs_peers,
    CASE
        WHEN e.monthly_income < 0.85 * r.role_level_avg THEN 'Underpaid vs peers'
        WHEN e.monthly_income > 1.15 * r.role_level_avg THEN 'Above peers'
        ELSE 'In line with peers'
    END                                                  AS pay_position,
    e.performance_rating,
    e.attrition
FROM employees e
JOIN (
    SELECT job_role, job_level, AVG(monthly_income) AS role_level_avg
    FROM employees
    GROUP BY job_role, job_level
) r ON r.job_role = e.job_role AND r.job_level = e.job_level;

-- V5: Executive KPI strip - single row, powers the dashboard KPI cards.
CREATE OR REPLACE VIEW vw_executive_kpis AS
SELECT
    COUNT(*)                                            AS total_employees,
    SUM(attrition_flag = 0)                             AS active_employees,
    SUM(attrition_flag)                                 AS leavers,
    ROUND(100 * AVG(attrition_flag), 2)                 AS attrition_rate,
    ROUND(100 * (1 - AVG(attrition_flag)), 2)           AS retention_rate,
    ROUND(AVG(monthly_income), 2)                       AS avg_salary,
    ROUND(SUM(monthly_income), 2)                       AS total_payroll,
    ROUND(AVG(age), 1)                                  AS avg_age,
    ROUND(AVG(years_at_company), 2)                     AS avg_experience,
    ROUND(AVG(job_satisfaction), 2)                     AS avg_satisfaction,
    ROUND(AVG(performance_rating), 2)                   AS avg_performance,
    COUNT(DISTINCT department)                           AS departments,
    COUNT(DISTINCT job_role)                             AS job_roles,
    ROUND(100 * AVG(over_time_flag), 2)                 AS pct_overtime,
    ROUND(100 * AVG(promotion_overdue), 2)              AS pct_promotion_overdue
FROM employees;

-- Verify all five views resolve
SELECT * FROM vw_executive_kpis;
SELECT * FROM vw_department_scorecard ORDER BY attrition_pct DESC;
SELECT * FROM vw_attrition_drivers ORDER BY dimension, attrition_pct DESC LIMIT 15;
SELECT * FROM vw_employee_risk WHERE risk_score >= 6 ORDER BY risk_score DESC LIMIT 10;
SELECT * FROM vw_compensation_benchmark WHERE pay_position = 'Underpaid vs peers' LIMIT 10;


/* ============================================================================
   A11. RECURSIVE CTE - a complete tenure spine
   ----------------------------------------------------------------------------
   Business question: are there tenure years with NO employees at all?
   Why it matters: GROUP BY only returns years that exist in the data. A tenure
   year with zero people silently vanishes from the curve, and the chart then
   implies a smooth progression that is not there. Generating the full spine and
   LEFT JOINing is the only way to see a true gap.
============================================================================ */
WITH RECURSIVE tenure_spine AS (
    SELECT 0 AS tenure_year
    UNION ALL
    SELECT tenure_year + 1
    FROM tenure_spine
    WHERE tenure_year < (SELECT MAX(years_at_company) FROM employees)
)
SELECT
    s.tenure_year,
    COALESCE(COUNT(e.employee_number), 0)               AS headcount,
    COALESCE(SUM(e.attrition_flag), 0)                  AS leavers,
    ROUND(100 * COALESCE(AVG(e.attrition_flag), 0), 2)  AS attrition_pct,
    CASE
        WHEN COUNT(e.employee_number) = 0 THEN 'GAP - no employees at this tenure'
        WHEN COUNT(e.employee_number) < 10 THEN 'Thin - rate is unreliable'
        ELSE 'OK'
    END                                                 AS data_quality
FROM tenure_spine s
LEFT JOIN employees e ON e.years_at_company = s.tenure_year
GROUP BY s.tenure_year
ORDER BY s.tenure_year;


/* ============================================================================
   A12. STORED PROCEDURE - parameterised department deep-dive
   ----------------------------------------------------------------------------
   Why: HRBPs ask the same set of questions about their own department every
   month. A procedure lets a non-SQL user run the full analysis by name, and
   guarantees everyone runs identical logic.
============================================================================ */
DROP PROCEDURE IF EXISTS sp_department_deep_dive;

DELIMITER $$
CREATE PROCEDURE sp_department_deep_dive(IN p_department VARCHAR(40))
BEGIN
    -- Guard clause: fail loudly on a typo. Returning an empty result set would
    -- be read as "this department has no attrition", which is dangerous.
    IF NOT EXISTS (SELECT 1 FROM employees WHERE department = p_department) THEN
        SELECT CONCAT('Department not found: ', p_department) AS error_message,
               (SELECT GROUP_CONCAT(DISTINCT department ORDER BY department
                                    SEPARATOR ' | ')
                FROM employees)                              AS valid_departments;
    ELSE
        -- 1. Headline
        SELECT
            p_department                                    AS department,
            COUNT(*)                                        AS headcount,
            SUM(attrition_flag)                             AS leavers,
            ROUND(100 * AVG(attrition_flag), 2)             AS attrition_pct,
            ROUND(100 * (SELECT AVG(attrition_flag) FROM employees), 2)
                                                            AS company_attrition_pct,
            ROUND(AVG(monthly_income), 2)                   AS avg_salary,
            ROUND(AVG(job_satisfaction), 2)                 AS avg_satisfaction,
            ROUND(100 * AVG(over_time_flag), 2)             AS pct_overtime
        FROM employees
        WHERE department = p_department;

        -- 2. Attrition by role within the department
        SELECT
            job_role,
            COUNT(*)                                        AS headcount,
            SUM(attrition_flag)                             AS leavers,
            ROUND(100 * AVG(attrition_flag), 2)             AS attrition_pct,
            ROUND(AVG(monthly_income), 2)                   AS avg_salary
        FROM employees
        WHERE department = p_department
        GROUP BY job_role
        ORDER BY attrition_pct DESC;

        -- 3. The department's own risk drivers
        SELECT 'Overtime' AS driver,
               ROUND(100 * AVG(CASE WHEN over_time = 'Yes' THEN attrition_flag END), 2) AS attrition_when_present,
               ROUND(100 * AVG(CASE WHEN over_time = 'No'  THEN attrition_flag END), 2) AS attrition_when_absent
        FROM employees WHERE department = p_department
        UNION ALL
        SELECT 'Low job satisfaction',
               ROUND(100 * AVG(CASE WHEN job_satisfaction <= 2 THEN attrition_flag END), 2),
               ROUND(100 * AVG(CASE WHEN job_satisfaction >  2 THEN attrition_flag END), 2)
        FROM employees WHERE department = p_department
        UNION ALL
        SELECT 'No stock options',
               ROUND(100 * AVG(CASE WHEN stock_option_level = 0 THEN attrition_flag END), 2),
               ROUND(100 * AVG(CASE WHEN stock_option_level > 0 THEN attrition_flag END), 2)
        FROM employees WHERE department = p_department
        UNION ALL
        SELECT 'First year',
               ROUND(100 * AVG(CASE WHEN years_at_company <= 1 THEN attrition_flag END), 2),
               ROUND(100 * AVG(CASE WHEN years_at_company >  1 THEN attrition_flag END), 2)
        FROM employees WHERE department = p_department;

        -- 4. The department's retention watch list
        SELECT
            employee_number, job_role, job_level, monthly_income,
            years_at_company, risk_score, risk_factors
        FROM vw_employee_risk
        WHERE department = p_department
          AND attrition = 'No'
          AND risk_score >= 4
        ORDER BY risk_score DESC, monthly_income DESC
        LIMIT 20;
    END IF;
END$$
DELIMITER ;

-- Example calls
CALL sp_department_deep_dive('Sales');
CALL sp_department_deep_dive('Human Resources');
CALL sp_department_deep_dive('Marketing');      -- demonstrates the guard clause


/* ============================================================================
   A13. QUERY TUNING
   ----------------------------------------------------------------------------
   Why this section exists: a query that is correct but slow does not survive
   contact with production. Reading a plan is what separates writing SQL from
   owning a pipeline.

   Honest caveat: at 1,470 rows MySQL will often choose a full scan because it
   is genuinely cheaper than an index lookup. That is the optimiser being
   right, not the index being wrong. These plans are read for the PATTERN,
   which is what matters when the table reaches a million rows.
============================================================================ */

-- Does the department roll-up use the covering index?
EXPLAIN
SELECT department, AVG(attrition_flag)
FROM employees
GROUP BY department;
-- Expect key = idx_dept_attrition, Extra = "Using index" - meaning the answer
-- came from the index alone without reading any table row.

-- ANTI-PATTERN vs SARGABLE EQUIVALENT ---------------------------------------
EXPLAIN
SELECT COUNT(*) FROM employees
WHERE YEAR(DATE_SUB(CURDATE(), INTERVAL years_at_company YEAR)) < 2015;
-- SLOW: wrapping a column in a function makes the predicate non-sargable, so
-- MySQL must evaluate the expression on every row. A full scan is guaranteed.

EXPLAIN
SELECT COUNT(*) FROM employees
WHERE years_at_company > 10;
-- FAST: a plain range predicate on the bare column, so an index is usable.
-- Same logical question, far better plan. This is exactly why the schema
-- pre-computes tenure_band and age_band as stored generated columns.

-- Index inventory
SELECT
    INDEX_NAME,
    GROUP_CONCAT(COLUMN_NAME ORDER BY SEQ_IN_INDEX) AS indexed_columns,
    INDEX_TYPE,
    NON_UNIQUE
FROM information_schema.STATISTICS
WHERE TABLE_SCHEMA = 'hr_analytics'
  AND TABLE_NAME   = 'employees'
GROUP BY INDEX_NAME, INDEX_TYPE, NON_UNIQUE
ORDER BY INDEX_NAME;

-- Storage cost of those indexes: is each one earning its keep?
SELECT
    TABLE_NAME,
    TABLE_ROWS,
    ROUND(DATA_LENGTH  / 1024, 1)                            AS data_kb,
    ROUND(INDEX_LENGTH / 1024, 1)                            AS index_kb,
    ROUND(100 * INDEX_LENGTH / NULLIF(DATA_LENGTH, 0), 1)    AS index_overhead_pct
FROM information_schema.TABLES
WHERE TABLE_SCHEMA = 'hr_analytics'
ORDER BY TABLE_NAME;

/* ============================================================================
   END OF SQL PIPELINE
   Next: Excel Dashboard/HR Dashboard.xlsx
============================================================================ */
