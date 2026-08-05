/* ============================================================================
   HR ANALYTICS  |  04 - BUSINESS ANALYSIS  (Q1 - Q42)
   ----------------------------------------------------------------------------
   Purpose : Answer the questions an HR director, HRBP or department head
             actually asks, in the language they ask them in.
   Engine  : MySQL 8.0+
   Run     : mysql -u root -p hr_analytics < "SQL/04_business_analysis.sql"

   STRUCTURE
     A. Attrition: where and who        Q1  - Q9
     B. Compensation                    Q10 - Q16
     C. Satisfaction & engagement       Q17 - Q23
     D. Promotion & career growth       Q24 - Q29
     E. Workforce demographics          Q30 - Q35
     F. Operational & retention actions Q36 - Q42

   EVERY QUESTION CARRIES:
     Q  - the question in business language
     >  - who asks it and what they do with the answer

   TWO RULES APPLIED THROUGHOUT
   ----------------------------
   1. LIFT, NOT COUNT. Every rate is compared to the 16.12% company baseline.
      Ranking by leaver count just re-discovers which department is biggest.
   2. SHOW THE DENOMINATOR. Segments under 30 employees are flagged. A 40%
      attrition rate on 5 people is noise, and acting on it wastes budget.
============================================================================ */

USE hr_analytics;

-- Company baseline, referenced throughout: 16.12%
SET @baseline := (SELECT AVG(attrition_flag) FROM employees);


/* ############################################################################
   SECTION A - ATTRITION: WHERE AND WHO
   ######################################################################### */

/* ---------------------------------------------------------------------------
   Q1. Which department has the highest attrition?
   > HR director. Decides where the retention budget goes first. Note this is
     asked by RATE, not by leaver count - R&D loses the most people simply
     because it employs the most.
--------------------------------------------------------------------------- */
SELECT
    department,
    COUNT(*)                                        AS headcount,
    SUM(attrition_flag)                             AS leavers,
    ROUND(100 * AVG(attrition_flag), 2)             AS attrition_pct,
    ROUND(AVG(attrition_flag) / @baseline, 2)       AS lift_vs_company,
    ROUND(100 * SUM(attrition_flag)
          / (SELECT SUM(attrition_flag) FROM employees), 2) AS pct_of_all_leavers
FROM employees
GROUP BY department
ORDER BY attrition_pct DESC;
-- Read both columns: Sales has the highest RATE (20.63%), but R&D contributes
-- the most LEAVERS (56% of them). Rate tells you where the problem is worst;
-- count tells you where the volume is. A retention programme needs both.


/* ---------------------------------------------------------------------------
   Q2. Which department has the LOWEST attrition, and what is it doing right?
   > HR director. The internal benchmark - copy this department's practices
     rather than importing an external playbook.
--------------------------------------------------------------------------- */
SELECT
    department,
    COUNT(*)                                        AS headcount,
    ROUND(100 * AVG(attrition_flag), 2)             AS attrition_pct,
    ROUND(AVG(monthly_income), 2)                   AS avg_salary,
    ROUND(AVG(job_satisfaction), 2)                 AS avg_job_satisfaction,
    ROUND(AVG(work_life_balance), 2)                AS avg_work_life_balance,
    ROUND(100 * AVG(over_time_flag), 2)             AS pct_overtime,
    ROUND(100 * AVG(promotion_overdue), 2)          AS pct_promotion_overdue,
    ROUND(AVG(years_at_company), 2)                 AS avg_tenure
FROM employees
GROUP BY department
ORDER BY attrition_pct ASC;


/* ---------------------------------------------------------------------------
   Q3. Which job roles are haemorrhaging people?
   > HRBP. Role-level is where an intervention is actually designed - you
     cannot fix "Sales", but you can fix the Sales Representative role.
--------------------------------------------------------------------------- */
SELECT
    job_role,
    department,
    COUNT(*)                                        AS headcount,
    SUM(attrition_flag)                             AS leavers,
    ROUND(100 * AVG(attrition_flag), 2)             AS attrition_pct,
    ROUND(AVG(attrition_flag) / @baseline, 2)       AS lift_vs_company,
    ROUND(AVG(monthly_income), 2)                   AS avg_salary,
    ROUND(AVG(job_satisfaction), 2)                 AS avg_satisfaction,
    IF(COUNT(*) < 30, 'SMALL BASE', '')             AS caveat
FROM employees
GROUP BY job_role, department
ORDER BY attrition_pct DESC;


/* ---------------------------------------------------------------------------
   Q4. Which job roles are the most stable?
   > Workforce planning. Stable roles need less hiring buffer; volatile roles
     need a permanent pipeline.
--------------------------------------------------------------------------- */
SELECT
    job_role,
    COUNT(*)                                        AS headcount,
    ROUND(100 * AVG(attrition_flag), 2)             AS attrition_pct,
    ROUND(AVG(job_level), 2)                        AS avg_job_level,
    ROUND(AVG(monthly_income), 2)                   AS avg_salary,
    ROUND(AVG(years_at_company), 2)                 AS avg_tenure
FROM employees
GROUP BY job_role
ORDER BY attrition_pct ASC
LIMIT 5;


/* ---------------------------------------------------------------------------
   Q5. Does overtime drive attrition?
   > HR director + operations. The single most actionable finding in the data,
     because overtime is a management decision, not a fixed employee attribute.
--------------------------------------------------------------------------- */
SELECT
    over_time                                       AS works_overtime,
    COUNT(*)                                        AS headcount,
    ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_workforce,
    SUM(attrition_flag)                             AS leavers,
    ROUND(100 * AVG(attrition_flag), 2)             AS attrition_pct,
    ROUND(AVG(attrition_flag) / @baseline, 2)       AS lift_vs_company,
    ROUND(100 * SUM(attrition_flag)
          / (SELECT SUM(attrition_flag) FROM employees), 2) AS pct_of_all_leavers
FROM employees
GROUP BY over_time
ORDER BY attrition_pct DESC;


/* ---------------------------------------------------------------------------
   Q6. Does overtime compound with low satisfaction?
   > HR director. Identifies the highest-risk population in the company, and
     shows that these factors multiply rather than simply add.
--------------------------------------------------------------------------- */
SELECT
    s.label                                         AS job_satisfaction,
    SUM(e.over_time = 'No')                         AS n_no_overtime,
    ROUND(100 * AVG(CASE WHEN e.over_time = 'No'  THEN e.attrition_flag END), 2)
                                                    AS attrition_no_overtime,
    SUM(e.over_time = 'Yes')                        AS n_overtime,
    ROUND(100 * AVG(CASE WHEN e.over_time = 'Yes' THEN e.attrition_flag END), 2)
                                                    AS attrition_overtime,
    ROUND(AVG(CASE WHEN e.over_time = 'Yes' THEN e.attrition_flag END)
        / NULLIF(AVG(CASE WHEN e.over_time = 'No' THEN e.attrition_flag END), 0), 2)
                                                    AS overtime_multiplier
FROM employees e
JOIN satisfaction_scale s ON s.score = e.job_satisfaction
GROUP BY s.score, s.label
ORDER BY s.score;
-- The action: an employee who is both dissatisfied AND on overtime is the
-- single highest-risk profile. Removing overtime is the lever HR controls.


/* ---------------------------------------------------------------------------
   Q7. What is attrition by age group?
   > Talent acquisition. Young-hire attrition means the graduate programme, not
     the retention programme, needs fixing.
--------------------------------------------------------------------------- */
SELECT
    age_band,
    COUNT(*)                                        AS headcount,
    SUM(attrition_flag)                             AS leavers,
    ROUND(100 * AVG(attrition_flag), 2)             AS attrition_pct,
    ROUND(AVG(attrition_flag) / @baseline, 2)       AS lift_vs_company,
    ROUND(AVG(monthly_income), 2)                   AS avg_salary,
    ROUND(AVG(job_level), 2)                        AS avg_job_level
FROM employees
GROUP BY age_band
ORDER BY age_band;


/* ---------------------------------------------------------------------------
   Q8. What is attrition by salary band?
   > Compensation committee. Tests whether pay is buying retention.
--------------------------------------------------------------------------- */
SELECT
    salary_slab,
    COUNT(*)                                        AS headcount,
    SUM(attrition_flag)                             AS leavers,
    ROUND(100 * AVG(attrition_flag), 2)             AS attrition_pct,
    ROUND(AVG(attrition_flag) / @baseline, 2)       AS lift_vs_company,
    ROUND(AVG(job_level), 2)                        AS avg_job_level,
    ROUND(AVG(age), 1)                              AS avg_age
FROM employees
GROUP BY salary_slab
ORDER BY FIELD(salary_slab, '<3K','3K-6K','6K-10K','10K-15K','15K+');
-- CAUTION: salary and job level are heavily confounded. Low earners are mostly
-- junior, and junior staff leave more for reasons beyond pay. Q13 controls for
-- this properly.


/* ---------------------------------------------------------------------------
   Q9. When in their tenure do people leave?
   > HR director. Determines whether the fix is onboarding or long-term career
     development. These need completely different budgets and owners.
--------------------------------------------------------------------------- */
SELECT
    tenure_band,
    COUNT(*)                                        AS headcount,
    SUM(attrition_flag)                             AS leavers,
    ROUND(100 * AVG(attrition_flag), 2)             AS attrition_pct,
    ROUND(AVG(attrition_flag) / @baseline, 2)       AS lift_vs_company,
    ROUND(100 * SUM(attrition_flag)
          / (SELECT SUM(attrition_flag) FROM employees), 2) AS pct_of_all_leavers
FROM employees
GROUP BY tenure_band
ORDER BY FIELD(tenure_band, '0-1 yr','2-3 yrs','4-5 yrs','6-10 yrs','10+ yrs');

-- Q9.1 The exact shape of the first-year cliff, year by year.
SELECT
    years_at_company,
    COUNT(*)                                        AS headcount,
    SUM(attrition_flag)                             AS leavers,
    ROUND(100 * AVG(attrition_flag), 2)             AS attrition_pct
FROM employees
GROUP BY years_at_company
HAVING headcount >= 10          -- suppress the noisy long tail
ORDER BY years_at_company;


/* ############################################################################
   SECTION B - COMPENSATION
   ######################################################################### */

/* ---------------------------------------------------------------------------
   Q10. What is the average salary by department?
   > Finance + HR. Budget planning and inter-department equity review.
--------------------------------------------------------------------------- */
SELECT
    department,
    COUNT(*)                                        AS headcount,
    ROUND(AVG(monthly_income), 2)                   AS avg_salary,
    ROUND(MIN(monthly_income), 2)                   AS min_salary,
    ROUND(MAX(monthly_income), 2)                   AS max_salary,
    ROUND(SUM(monthly_income), 2)                   AS total_payroll,
    ROUND(100 * SUM(monthly_income) / SUM(SUM(monthly_income)) OVER (), 2)
                                                    AS pct_of_payroll,
    ROUND(AVG(job_level), 2)                        AS avg_job_level
FROM employees
GROUP BY department
ORDER BY avg_salary DESC;
-- Always read avg_salary NEXT TO avg_job_level. A department paying more may
-- simply employ more senior people, which is not a pay-equity issue.


/* ---------------------------------------------------------------------------
   Q11. How does salary scale with seniority?
   > Compensation. Validates the pay structure. A compressed gap between levels
     removes the financial incentive to seek promotion.
--------------------------------------------------------------------------- */
SELECT
    job_level,
    COUNT(*)                                        AS headcount,
    ROUND(AVG(monthly_income), 2)                   AS avg_salary,
    ROUND(MIN(monthly_income), 2)                   AS min_salary,
    ROUND(MAX(monthly_income), 2)                   AS max_salary,
    ROUND(100 * AVG(attrition_flag), 2)             AS attrition_pct,
    ROUND(100 * (AVG(monthly_income)
          / LAG(AVG(monthly_income)) OVER (ORDER BY job_level) - 1), 1)
                                                    AS pct_jump_from_prev_level
FROM employees
GROUP BY job_level
ORDER BY job_level;


/* ---------------------------------------------------------------------------
   Q12. Were leavers paid less than the people who stayed?
   > Compensation committee. The obvious question - and the naive version of it
     is misleading, which is why Q13 exists.
--------------------------------------------------------------------------- */
SELECT
    attrition                                       AS left_company,
    COUNT(*)                                        AS employees,
    ROUND(AVG(monthly_income), 2)                   AS avg_salary,
    ROUND(AVG(job_level), 2)                        AS avg_job_level,
    ROUND(AVG(age), 1)                              AS avg_age,
    ROUND(AVG(years_at_company), 2)                 AS avg_tenure
FROM employees
GROUP BY attrition;
-- The raw gap looks enormous (~38%), but look at avg_job_level: leavers are
-- far more junior. Most of that "pay gap" is a seniority gap. Q13 controls it.


/* ---------------------------------------------------------------------------
   Q13. Controlling for job level, were leavers underpaid?
   > Compensation committee. THE honest version of Q12, and the only one that
     should reach a pay-review decision.
--------------------------------------------------------------------------- */
SELECT
    job_level,
    SUM(attrition_flag = 0)                         AS stayers,
    ROUND(AVG(CASE WHEN attrition_flag = 0 THEN monthly_income END), 2)
                                                    AS stayer_median_proxy,
    SUM(attrition_flag = 1)                         AS leavers,
    ROUND(AVG(CASE WHEN attrition_flag = 1 THEN monthly_income END), 2)
                                                    AS leaver_avg_salary,
    ROUND(100 * (AVG(CASE WHEN attrition_flag = 1 THEN monthly_income END)
          / NULLIF(AVG(CASE WHEN attrition_flag = 0 THEN monthly_income END), 0) - 1), 2)
                                                    AS pay_gap_pct,
    CASE
        WHEN AVG(CASE WHEN attrition_flag = 1 THEN monthly_income END)
             < 0.95 * AVG(CASE WHEN attrition_flag = 0 THEN monthly_income END)
             THEN 'Leavers underpaid at this level - investigate'
        WHEN AVG(CASE WHEN attrition_flag = 1 THEN monthly_income END)
             > 1.05 * AVG(CASE WHEN attrition_flag = 0 THEN monthly_income END)
             THEN 'Leavers were paid MORE - pay is not the driver here'
        ELSE 'No meaningful pay difference - look elsewhere'
    END                                             AS verdict
FROM employees
GROUP BY job_level
ORDER BY job_level;


/* ---------------------------------------------------------------------------
   Q14. Do employees paid below their own level's median leave more?
   > Compensation. The fair internal-equity test, and it produces a concrete
     list of people to re-band.
--------------------------------------------------------------------------- */
WITH level_median AS (
    -- MySQL has no MEDIAN(), so build it per job level with window functions.
    SELECT job_level, AVG(monthly_income) AS median_income
    FROM (
        SELECT job_level, monthly_income,
               ROW_NUMBER() OVER (PARTITION BY job_level ORDER BY monthly_income) AS rn,
               COUNT(*)     OVER (PARTITION BY job_level)                        AS cnt
        FROM employees
    ) r
    WHERE rn IN (FLOOR((cnt + 1) / 2), CEILING((cnt + 1) / 2))
    GROUP BY job_level
)
SELECT
    CASE WHEN e.monthly_income < lm.median_income
         THEN 'Below their level median'
         ELSE 'At or above their level median' END   AS pay_position,
    COUNT(*)                                        AS headcount,
    SUM(e.attrition_flag)                           AS leavers,
    ROUND(100 * AVG(e.attrition_flag), 2)           AS attrition_pct,
    ROUND(AVG(e.attrition_flag) / @baseline, 2)     AS lift_vs_company
FROM employees e
JOIN level_median lm ON lm.job_level = e.job_level
GROUP BY pay_position
ORDER BY attrition_pct DESC;


/* ---------------------------------------------------------------------------
   Q15. Does a bigger pay rise reduce attrition?
   > Compensation. Tests whether the annual increment is buying loyalty. If it
     is not, the increment budget could be better spent.
--------------------------------------------------------------------------- */
SELECT
    CASE
        WHEN percent_salary_hike < 13 THEN '1. 11-12% (low)'
        WHEN percent_salary_hike < 16 THEN '2. 13-15%'
        WHEN percent_salary_hike < 19 THEN '3. 16-18%'
        WHEN percent_salary_hike < 22 THEN '4. 19-21%'
        ELSE                               '5. 22%+ (high)'
    END                                             AS salary_hike_band,
    COUNT(*)                                        AS headcount,
    ROUND(AVG(percent_salary_hike), 1)              AS avg_hike_pct,
    ROUND(100 * AVG(attrition_flag), 2)             AS attrition_pct,
    ROUND(AVG(performance_rating), 2)               AS avg_performance,
    ROUND(AVG(monthly_income), 2)                   AS avg_salary
FROM employees
GROUP BY salary_hike_band
ORDER BY salary_hike_band;


/* ---------------------------------------------------------------------------
   Q16. Do stock options retain people?
   > Total rewards. Stock options are a cheap retention lever relative to base
     pay because the cost is deferred and conditional.
--------------------------------------------------------------------------- */
SELECT
    stock_option_level,
    COUNT(*)                                        AS headcount,
    ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_workforce,
    SUM(attrition_flag)                             AS leavers,
    ROUND(100 * AVG(attrition_flag), 2)             AS attrition_pct,
    ROUND(AVG(attrition_flag) / @baseline, 2)       AS lift_vs_company,
    ROUND(AVG(monthly_income), 2)                   AS avg_salary,
    ROUND(AVG(job_level), 2)                        AS avg_job_level
FROM employees
GROUP BY stock_option_level
ORDER BY stock_option_level;


/* ############################################################################
   SECTION C - SATISFACTION & ENGAGEMENT
   ######################################################################### */

/* ---------------------------------------------------------------------------
   Q17. How does job satisfaction relate to attrition?
   > HR director. Satisfaction is the LEADING indicator; attrition is the
     lagging one. This is where intervention still has time to work.
--------------------------------------------------------------------------- */
SELECT
    s.label                                         AS job_satisfaction,
    COUNT(*)                                        AS headcount,
    SUM(e.attrition_flag)                           AS leavers,
    ROUND(100 * AVG(e.attrition_flag), 2)           AS attrition_pct,
    ROUND(AVG(e.attrition_flag) / @baseline, 2)     AS lift_vs_company,
    ROUND(AVG(e.monthly_income), 2)                 AS avg_salary,
    ROUND(100 * AVG(e.over_time_flag), 2)           AS pct_overtime
FROM employees e
JOIN satisfaction_scale s ON s.score = e.job_satisfaction
GROUP BY s.score, s.label
ORDER BY s.score;


/* ---------------------------------------------------------------------------
   Q18. Which satisfaction dimension predicts attrition most strongly?
   > HR director. Engagement budget is finite. This ranks where to spend it.
--------------------------------------------------------------------------- */
SELECT 'Job Satisfaction' AS dimension,
       ROUND(100 * AVG(CASE WHEN job_satisfaction = 1 THEN attrition_flag END), 2) AS attrition_at_lowest,
       ROUND(100 * AVG(CASE WHEN job_satisfaction = 4 THEN attrition_flag END), 2) AS attrition_at_highest,
       SUM(job_satisfaction = 1)                                                   AS n_at_lowest
FROM employees
UNION ALL
SELECT 'Environment Satisfaction',
       ROUND(100 * AVG(CASE WHEN environment_satisfaction = 1 THEN attrition_flag END), 2),
       ROUND(100 * AVG(CASE WHEN environment_satisfaction = 4 THEN attrition_flag END), 2),
       SUM(environment_satisfaction = 1)
FROM employees
UNION ALL
SELECT 'Work-Life Balance',
       ROUND(100 * AVG(CASE WHEN work_life_balance = 1 THEN attrition_flag END), 2),
       ROUND(100 * AVG(CASE WHEN work_life_balance = 4 THEN attrition_flag END), 2),
       SUM(work_life_balance = 1)
FROM employees
UNION ALL
SELECT 'Job Involvement',
       ROUND(100 * AVG(CASE WHEN job_involvement = 1 THEN attrition_flag END), 2),
       ROUND(100 * AVG(CASE WHEN job_involvement = 4 THEN attrition_flag END), 2),
       SUM(job_involvement = 1)
FROM employees
UNION ALL
SELECT 'Relationship Satisfaction',
       ROUND(100 * AVG(CASE WHEN relationship_satisfaction = 1 THEN attrition_flag END), 2),
       ROUND(100 * AVG(CASE WHEN relationship_satisfaction = 4 THEN attrition_flag END), 2),
       SUM(relationship_satisfaction = 1)
FROM employees
ORDER BY attrition_at_lowest DESC;
-- The spread between lowest and highest is the size of the lever. A dimension
-- where both ends look similar is not worth an engagement programme.


/* ---------------------------------------------------------------------------
   Q19. How does work-life balance affect attrition?
   > HR director + line managers. Directly actionable through workload and
     scheduling decisions, unlike most attrition drivers.
--------------------------------------------------------------------------- */
SELECT
    w.label                                         AS work_life_balance,
    COUNT(*)                                        AS headcount,
    ROUND(100 * AVG(e.attrition_flag), 2)           AS attrition_pct,
    ROUND(AVG(e.attrition_flag) / @baseline, 2)     AS lift_vs_company,
    ROUND(100 * AVG(e.over_time_flag), 2)           AS pct_overtime,
    ROUND(AVG(e.distance_from_home), 1)             AS avg_commute_miles,
    IF(COUNT(*) < 30, 'SMALL BASE', '')             AS caveat
FROM employees e
JOIN worklife_scale w ON w.score = e.work_life_balance
GROUP BY w.score, w.label
ORDER BY w.score;


/* ---------------------------------------------------------------------------
   Q20. Does environment satisfaction vary by department?
   > Facilities + HRBP. If one department reports a poor environment, the fix
     may be physical or managerial rather than a people problem.
--------------------------------------------------------------------------- */
SELECT
    department,
    ROUND(AVG(environment_satisfaction), 2)         AS avg_env_satisfaction,
    ROUND(AVG(job_satisfaction), 2)                 AS avg_job_satisfaction,
    ROUND(AVG(work_life_balance), 2)                AS avg_work_life_balance,
    ROUND(AVG(relationship_satisfaction), 2)        AS avg_relationship_satisfaction,
    ROUND(100 * AVG(environment_satisfaction <= 2), 2) AS pct_dissatisfied_environment,
    ROUND(100 * AVG(attrition_flag), 2)             AS attrition_pct
FROM employees
GROUP BY department
ORDER BY avg_env_satisfaction ASC;


/* ---------------------------------------------------------------------------
   Q21. How much does business travel cost in attrition?
   > Operations + HR. Travel policy is a controllable lever, and the trade-off
     between client coverage and retention can be quantified.
--------------------------------------------------------------------------- */
SELECT
    business_travel,
    COUNT(*)                                        AS headcount,
    ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_workforce,
    SUM(attrition_flag)                             AS leavers,
    ROUND(100 * AVG(attrition_flag), 2)             AS attrition_pct,
    ROUND(AVG(attrition_flag) / @baseline, 2)       AS lift_vs_company,
    ROUND(AVG(work_life_balance), 2)                AS avg_work_life_balance,
    ROUND(AVG(monthly_income), 2)                   AS avg_salary
FROM employees
GROUP BY business_travel
ORDER BY attrition_pct DESC;


/* ---------------------------------------------------------------------------
   Q22. Does the commute matter?
   > HR + facilities. Informs hybrid-working and office-location policy.
--------------------------------------------------------------------------- */
SELECT
    CASE
        WHEN distance_from_home <=  5 THEN '1. 0-5 miles'
        WHEN distance_from_home <= 10 THEN '2. 6-10 miles'
        WHEN distance_from_home <= 20 THEN '3. 11-20 miles'
        ELSE                               '4. 20+ miles'
    END                                             AS commute_band,
    COUNT(*)                                        AS headcount,
    ROUND(100 * AVG(attrition_flag), 2)             AS attrition_pct,
    ROUND(AVG(attrition_flag) / @baseline, 2)       AS lift_vs_company,
    ROUND(AVG(work_life_balance), 2)                AS avg_work_life_balance,
    ROUND(100 * AVG(over_time_flag), 2)             AS pct_overtime
FROM employees
GROUP BY commute_band
ORDER BY commute_band;


/* ---------------------------------------------------------------------------
   Q23. Does training reduce attrition?
   > L&D. Justifies (or challenges) the training budget.
--------------------------------------------------------------------------- */
SELECT
    training_times_last_year                        AS training_sessions,
    COUNT(*)                                        AS headcount,
    ROUND(100 * AVG(attrition_flag), 2)             AS attrition_pct,
    ROUND(AVG(attrition_flag) / @baseline, 2)       AS lift_vs_company,
    ROUND(AVG(job_satisfaction), 2)                 AS avg_satisfaction,
    ROUND(AVG(performance_rating), 2)               AS avg_performance,
    IF(COUNT(*) < 30, 'SMALL BASE', '')             AS caveat
FROM employees
GROUP BY training_times_last_year
ORDER BY training_times_last_year;


/* ############################################################################
   SECTION D - PROMOTION & CAREER GROWTH
   ######################################################################### */

/* ---------------------------------------------------------------------------
   Q24. Does waiting longer for a promotion increase attrition?
   > HR director. WARNING: the raw answer to this question is MISLEADING.
     Read Q25 before acting on it.
--------------------------------------------------------------------------- */
SELECT
    years_since_last_promotion,
    COUNT(*)                                        AS headcount,
    SUM(attrition_flag)                             AS leavers,
    ROUND(100 * AVG(attrition_flag), 2)             AS attrition_pct,
    ROUND(AVG(years_at_company), 2)                 AS avg_tenure,
    IF(COUNT(*) < 30, 'SMALL BASE', '')             AS caveat
FROM employees
GROUP BY years_since_last_promotion
ORDER BY years_since_last_promotion;


/* ---------------------------------------------------------------------------
   Q25. The promotion paradox - and why the raw number lies
   > HR director. THE most important methodological query in this project.

     Raw finding:  promotion-overdue employees leave LESS (13.67%) than
                   recently-promoted ones (16.96%). That would imply HR should
                   de-prioritise promotions - which is wrong.

     Why it is wrong: "overdue" requires 3+ years since promotion, so the group
                   STRUCTURALLY CANNOT contain a first-year hire. First-year
                   hires leave at 34.88%, and they sit entirely in the
                   comparison group, dragging its rate up.

     This is Simpson's paradox. Controlling for tenure REVERSES the direction.
--------------------------------------------------------------------------- */
-- 25.1 The misleading raw comparison
SELECT
    IF(promotion_overdue = 1, 'Overdue (3+ yrs)', 'Promoted recently') AS promotion_status,
    COUNT(*)                                        AS headcount,
    ROUND(100 * AVG(attrition_flag), 2)             AS attrition_pct,
    ROUND(AVG(years_at_company), 2)                 AS avg_tenure,
    ROUND(100 * AVG(years_at_company <= 1), 2)      AS pct_first_year_hires
FROM employees
GROUP BY promotion_overdue;
-- Look at pct_first_year_hires: 0% in the overdue group by construction.
-- That single column explains the entire paradox.

-- 25.2 The same comparison, controlled WITHIN each tenure band
SELECT
    tenure_band,
    SUM(promotion_overdue = 0)                      AS n_not_overdue,
    ROUND(100 * AVG(CASE WHEN promotion_overdue = 0 THEN attrition_flag END), 2)
                                                    AS attrition_not_overdue,
    SUM(promotion_overdue = 1)                      AS n_overdue,
    ROUND(100 * AVG(CASE WHEN promotion_overdue = 1 THEN attrition_flag END), 2)
                                                    AS attrition_overdue,
    CASE
        WHEN SUM(promotion_overdue = 1) = 0 THEN 'No overdue employees possible'
        WHEN AVG(CASE WHEN promotion_overdue = 1 THEN attrition_flag END)
           > AVG(CASE WHEN promotion_overdue = 0 THEN attrition_flag END)
             THEN 'OVERDUE IS WORSE - as expected'
        ELSE 'overdue better'
    END                                             AS verdict
FROM employees
GROUP BY tenure_band
ORDER BY FIELD(tenure_band, '0-1 yr','2-3 yrs','4-5 yrs','6-10 yrs','10+ yrs');

-- 25.3 The clean comparison: employees with 5+ years tenure only
SELECT
    IF(promotion_overdue = 1, 'Overdue (3+ yrs)', 'Promoted recently') AS promotion_status,
    COUNT(*)                                        AS headcount,
    SUM(attrition_flag)                             AS leavers,
    ROUND(100 * AVG(attrition_flag), 2)             AS attrition_pct
FROM employees
WHERE years_at_company >= 5
GROUP BY promotion_overdue;
-- Controlled result: overdue 13.62% vs not-overdue 8.80% = 1.55x the risk.
-- Career stagnation IS a real driver. The raw number simply hid it.


/* ---------------------------------------------------------------------------
   Q26. Which employees are due for promotion right now?
   > HRBP. The operational output: a named list for the next talent review.
--------------------------------------------------------------------------- */
SELECT
    employee_number,
    department,
    job_role,
    job_level,
    years_at_company,
    years_since_last_promotion,
    years_in_current_role,
    monthly_income,
    performance_rating,
    job_satisfaction,
    over_time,
    CASE
        WHEN years_since_last_promotion >= 7 THEN '1. CRITICAL - 7+ years'
        WHEN years_since_last_promotion >= 5 THEN '2. HIGH - 5-6 years'
        ELSE                                      '3. REVIEW - 3-4 years'
    END                                             AS urgency
FROM employees
WHERE attrition_flag = 0                -- only current employees can be promoted
  AND promotion_overdue = 1
  AND performance_rating >= 3           -- and only if performing
ORDER BY years_since_last_promotion DESC, monthly_income DESC
LIMIT 30;


/* ---------------------------------------------------------------------------
   Q27. Are high performers being promoted?
   > HR director. If performance does not predict promotion, the appraisal
     process is decorative and high performers will eventually notice.
--------------------------------------------------------------------------- */
SELECT
    p.label                                         AS performance_rating,
    COUNT(*)                                        AS headcount,
    ROUND(AVG(e.years_since_last_promotion), 2)     AS avg_years_since_promotion,
    ROUND(100 * AVG(e.promotion_overdue), 2)        AS pct_promotion_overdue,
    ROUND(AVG(e.percent_salary_hike), 2)            AS avg_salary_hike_pct,
    ROUND(100 * AVG(e.attrition_flag), 2)           AS attrition_pct
FROM employees e
JOIN performance_scale p ON p.score = e.performance_rating
GROUP BY p.score, p.label
ORDER BY p.score;


/* ---------------------------------------------------------------------------
   Q28. Does time stuck in the same role drive attrition?
   > HR director. A cleaner stagnation measure than years-since-promotion,
     because it is not distorted by the tenure confound in Q25.
--------------------------------------------------------------------------- */
SELECT
    CASE
        WHEN years_in_current_role <= 2 THEN '1. 0-2 yrs (fresh)'
        WHEN years_in_current_role <= 4 THEN '2. 3-4 yrs'
        WHEN years_in_current_role <= 6 THEN '3. 5-6 yrs'
        ELSE                                 '4. 7+ yrs (stuck)'
    END                                             AS role_tenure_band,
    COUNT(*)                                        AS headcount,
    ROUND(100 * AVG(attrition_flag), 2)             AS attrition_pct,
    ROUND(AVG(attrition_flag) / @baseline, 2)       AS lift_vs_company,
    ROUND(AVG(years_at_company), 2)                 AS avg_company_tenure,
    ROUND(AVG(job_satisfaction), 2)                 AS avg_satisfaction
FROM employees
GROUP BY role_tenure_band
ORDER BY role_tenure_band;


/* ---------------------------------------------------------------------------
   Q29. Does manager relationship length affect retention?
   > HR director. "People leave managers, not companies" - testable here.
--------------------------------------------------------------------------- */
SELECT
    CASE
        WHEN years_with_curr_manager = 0 THEN '1. New manager (<1 yr)'
        WHEN years_with_curr_manager <= 2 THEN '2. 1-2 yrs'
        WHEN years_with_curr_manager <= 4 THEN '3. 3-4 yrs'
        WHEN years_with_curr_manager <= 7 THEN '4. 5-7 yrs'
        ELSE                                   '5. 8+ yrs'
    END                                             AS manager_relationship,
    COUNT(*)                                        AS headcount,
    ROUND(100 * AVG(attrition_flag), 2)             AS attrition_pct,
    ROUND(AVG(attrition_flag) / @baseline, 2)       AS lift_vs_company,
    ROUND(AVG(relationship_satisfaction), 2)        AS avg_relationship_satisfaction,
    ROUND(AVG(job_satisfaction), 2)                 AS avg_job_satisfaction
FROM employees
GROUP BY manager_relationship
ORDER BY manager_relationship;


/* ############################################################################
   SECTION E - WORKFORCE DEMOGRAPHICS
   ######################################################################### */

/* ---------------------------------------------------------------------------
   Q30. Does attrition differ by gender?
   > HR director + legal. Must be answered with data, never assumption.
--------------------------------------------------------------------------- */
SELECT
    gender,
    COUNT(*)                                        AS headcount,
    ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_workforce,
    SUM(attrition_flag)                             AS leavers,
    ROUND(100 * AVG(attrition_flag), 2)             AS attrition_pct,
    ROUND(AVG(attrition_flag) / @baseline, 2)       AS lift_vs_company,
    ROUND(AVG(job_level), 2)                        AS avg_job_level,
    ROUND(AVG(job_satisfaction), 2)                 AS avg_satisfaction
FROM employees
GROUP BY gender;


/* ---------------------------------------------------------------------------
   Q31. Is there a gender pay gap once job level is controlled?
   > HR director + legal. The raw gap is confounded by role and level mix.
     Comparing within level is the only defensible version of this analysis.
--------------------------------------------------------------------------- */
SELECT
    job_level,
    SUM(gender = 'Male')                            AS male_n,
    ROUND(AVG(CASE WHEN gender = 'Male'   THEN monthly_income END), 2) AS male_avg_salary,
    SUM(gender = 'Female')                          AS female_n,
    ROUND(AVG(CASE WHEN gender = 'Female' THEN monthly_income END), 2) AS female_avg_salary,
    ROUND(100 * (AVG(CASE WHEN gender = 'Female' THEN monthly_income END)
          / NULLIF(AVG(CASE WHEN gender = 'Male' THEN monthly_income END), 0) - 1), 2)
                                                    AS female_vs_male_pct
FROM employees
GROUP BY job_level
ORDER BY job_level;
-- A near-zero gap within every level means the aggregate gap (if any) comes
-- from level DISTRIBUTION, not from unequal pay for equal work. Those are two
-- different problems with two different fixes.


/* ---------------------------------------------------------------------------
   Q32. Does marital status relate to attrition?
   > HR. Likely a proxy for age and life stage rather than a cause in itself -
     interpret carefully and never use for hiring decisions.
--------------------------------------------------------------------------- */
SELECT
    marital_status,
    COUNT(*)                                        AS headcount,
    ROUND(100 * AVG(attrition_flag), 2)             AS attrition_pct,
    ROUND(AVG(attrition_flag) / @baseline, 2)       AS lift_vs_company,
    ROUND(AVG(age), 1)                              AS avg_age,
    ROUND(AVG(monthly_income), 2)                   AS avg_salary,
    ROUND(100 * AVG(over_time_flag), 2)             AS pct_overtime
FROM employees
GROUP BY marital_status
ORDER BY attrition_pct DESC;
-- Note avg_age: single employees are younger, and young employees leave more.
-- This is very likely an age effect wearing a marital-status label.


/* ---------------------------------------------------------------------------
   Q33. Which education fields have the highest attrition?
   > Talent acquisition. Informs which campus pipelines need better
     expectation-setting - but several groups here are small.
--------------------------------------------------------------------------- */
SELECT
    education_field,
    COUNT(*)                                        AS headcount,
    SUM(attrition_flag)                             AS leavers,
    ROUND(100 * AVG(attrition_flag), 2)             AS attrition_pct,
    ROUND(AVG(attrition_flag) / @baseline, 2)       AS lift_vs_company,
    ROUND(AVG(monthly_income), 2)                   AS avg_salary,
    IF(COUNT(*) < 30, 'SMALL BASE - directional only', '') AS caveat
FROM employees
GROUP BY education_field
ORDER BY attrition_pct DESC;


/* ---------------------------------------------------------------------------
   Q34. Does education level relate to pay and attrition?
   > Compensation + TA. Tests whether the degree premium is real here.
--------------------------------------------------------------------------- */
SELECT
    es.label                                        AS education_level,
    COUNT(*)                                        AS headcount,
    ROUND(AVG(e.monthly_income), 2)                 AS avg_salary,
    ROUND(AVG(e.job_level), 2)                      AS avg_job_level,
    ROUND(100 * AVG(e.attrition_flag), 2)           AS attrition_pct,
    ROUND(AVG(e.total_working_years), 2)            AS avg_experience
FROM employees e
JOIN education_scale es ON es.score = e.education
GROUP BY es.score, es.label
ORDER BY es.score;


/* ---------------------------------------------------------------------------
   Q35. Do job-hoppers keep hopping?
   > Talent acquisition. If prior job count predicts attrition, it is a
     legitimate screening signal - and if it does not, it should not be used.
--------------------------------------------------------------------------- */
SELECT
    num_companies_worked                            AS prior_employers,
    COUNT(*)                                        AS headcount,
    ROUND(100 * AVG(attrition_flag), 2)             AS attrition_pct,
    ROUND(AVG(attrition_flag) / @baseline, 2)       AS lift_vs_company,
    ROUND(AVG(age), 1)                              AS avg_age,
    ROUND(AVG(total_working_years), 2)              AS avg_experience,
    IF(COUNT(*) < 30, 'SMALL BASE', '')             AS caveat
FROM employees
GROUP BY num_companies_worked
ORDER BY num_companies_worked;


/* ############################################################################
   SECTION F - OPERATIONAL & RETENTION ACTIONS
   ######################################################################### */

/* ---------------------------------------------------------------------------
   Q36. Which department-role combinations are the biggest problems?
   > HR director. Where a targeted intervention will move the company number
     most - combining rate (severity) with leaver count (volume).
--------------------------------------------------------------------------- */
SELECT
    department,
    job_role,
    COUNT(*)                                        AS headcount,
    SUM(attrition_flag)                             AS leavers,
    ROUND(100 * AVG(attrition_flag), 2)             AS attrition_pct,
    ROUND(AVG(attrition_flag) / @baseline, 2)       AS lift_vs_company,
    ROUND(100 * SUM(attrition_flag)
          / (SELECT SUM(attrition_flag) FROM employees), 2) AS pct_of_all_leavers,
    -- Priority score = severity x volume. A high rate on 8 people matters less
    -- than a moderate rate on 300.
    ROUND(AVG(attrition_flag) * SUM(attrition_flag), 2) AS priority_score
FROM employees
GROUP BY department, job_role
HAVING headcount >= 30              -- only segments large enough to act on
ORDER BY priority_score DESC;


/* ---------------------------------------------------------------------------
   Q37. What does attrition cost in monthly payroll terms?
   > CFO + HR. Converts a percentage into money, which is how retention
     investment actually gets approved.
--------------------------------------------------------------------------- */
SELECT
    department,
    SUM(attrition_flag)                             AS leavers,
    ROUND(SUM(CASE WHEN attrition_flag = 1 THEN monthly_income END), 2)
                                                    AS monthly_payroll_lost,
    ROUND(SUM(CASE WHEN attrition_flag = 1 THEN monthly_income END) * 12, 2)
                                                    AS annualised_salary_lost,
    -- Industry replacement cost is commonly estimated at 6-9 months of salary
    -- for a professional role. 6 months is used here as the conservative end.
    ROUND(SUM(CASE WHEN attrition_flag = 1 THEN monthly_income END) * 6, 2)
                                                    AS est_replacement_cost_6mo
FROM employees
GROUP BY department
ORDER BY monthly_payroll_lost DESC;
-- The 6-month multiplier is an ASSUMPTION, not a measurement from this data.
-- It is stated so the reader can substitute their own figure.


/* ---------------------------------------------------------------------------
   Q38. Who are the highest-risk current employees?
   > HRBP. The retention watch list. Risk score counts how many independently
     validated risk factors an employee carries.
--------------------------------------------------------------------------- */
SELECT
    employee_number,
    department,
    job_role,
    job_level,
    age,
    monthly_income,
    years_at_company,
    over_time,
    job_satisfaction,
    work_life_balance,
    stock_option_level,
    (over_time_flag
     + (job_satisfaction <= 2)
     + (environment_satisfaction <= 2)
     + (work_life_balance <= 2)
     + (years_at_company <= 1)
     + (stock_option_level = 0)
     + (business_travel = 'Travel Frequently')
     + promotion_overdue
     + (monthly_income < 3000))                     AS risk_score
FROM employees
WHERE attrition_flag = 0                            -- still employed
HAVING risk_score >= 5
ORDER BY risk_score DESC, monthly_income DESC
LIMIT 40;


/* ---------------------------------------------------------------------------
   Q39. How many risk factors does it take before attrition spikes?
   > HR director. Shows risk compounds rather than adding linearly, and sets
     the threshold for the watch list in Q38.
--------------------------------------------------------------------------- */
SELECT
    risk_score,
    COUNT(*)                                        AS headcount,
    SUM(attrition_flag)                             AS leavers,
    ROUND(100 * AVG(attrition_flag), 2)             AS attrition_pct,
    ROUND(AVG(attrition_flag) / @baseline, 2)       AS lift_vs_company
FROM (
    SELECT attrition_flag,
           (over_time_flag
            + (job_satisfaction <= 2)
            + (environment_satisfaction <= 2)
            + (work_life_balance <= 2)
            + (years_at_company <= 1)
            + (stock_option_level = 0)
            + (business_travel = 'Travel Frequently')
            + promotion_overdue
            + (monthly_income < 3000)) AS risk_score
    FROM employees
) scored
GROUP BY risk_score
ORDER BY risk_score;


/* ---------------------------------------------------------------------------
   Q40. Which high performers are at risk right now?
   > HR director. The most expensive attrition is a high performer leaving.
     This is the shortlist for immediate manager conversations.
--------------------------------------------------------------------------- */
SELECT
    employee_number,
    department,
    job_role,
    job_level,
    monthly_income,
    years_at_company,
    years_since_last_promotion,
    performance_rating,
    job_satisfaction,
    over_time,
    CONCAT_WS(', ',
        IF(over_time = 'Yes',            'overtime', NULL),
        IF(job_satisfaction <= 2,        'low satisfaction', NULL),
        IF(work_life_balance <= 2,       'poor work-life balance', NULL),
        IF(promotion_overdue = 1,        'promotion overdue', NULL),
        IF(stock_option_level = 0,       'no stock options', NULL)
    )                                               AS risk_factors
FROM employees
WHERE attrition_flag = 0
  AND performance_rating = 4                        -- Outstanding performers
  AND (over_time = 'Yes' OR job_satisfaction <= 2 OR promotion_overdue = 1)
ORDER BY monthly_income DESC
LIMIT 25;


/* ---------------------------------------------------------------------------
   Q41. What is the retention profile of the people who stay longest?
   > HR director. Defines what "good" looks like, so retention programmes
     have a target profile rather than only a list of problems.
--------------------------------------------------------------------------- */
SELECT
    'Long-tenured stayers (10+ yrs, still here)'    AS cohort,
    COUNT(*)                                        AS headcount,
    ROUND(AVG(monthly_income), 2)                   AS avg_salary,
    ROUND(AVG(job_level), 2)                        AS avg_job_level,
    ROUND(AVG(job_satisfaction), 2)                 AS avg_satisfaction,
    ROUND(AVG(work_life_balance), 2)                AS avg_work_life_balance,
    ROUND(100 * AVG(over_time_flag), 2)             AS pct_overtime,
    ROUND(AVG(stock_option_level), 2)               AS avg_stock_option_level,
    ROUND(AVG(training_times_last_year), 2)         AS avg_training_sessions
FROM employees
WHERE years_at_company >= 10 AND attrition_flag = 0
UNION ALL
SELECT
    'Early leavers (left within 2 yrs)',
    COUNT(*), ROUND(AVG(monthly_income), 2), ROUND(AVG(job_level), 2),
    ROUND(AVG(job_satisfaction), 2), ROUND(AVG(work_life_balance), 2),
    ROUND(100 * AVG(over_time_flag), 2), ROUND(AVG(stock_option_level), 2),
    ROUND(AVG(training_times_last_year), 2)
FROM employees
WHERE years_at_company <= 2 AND attrition_flag = 1
UNION ALL
SELECT
    'Company average',
    COUNT(*), ROUND(AVG(monthly_income), 2), ROUND(AVG(job_level), 2),
    ROUND(AVG(job_satisfaction), 2), ROUND(AVG(work_life_balance), 2),
    ROUND(100 * AVG(over_time_flag), 2), ROUND(AVG(stock_option_level), 2),
    ROUND(AVG(training_times_last_year), 2)
FROM employees;
-- Compare the rows: the contrast in pct_overtime and avg_stock_option_level
-- between long stayers and early leavers is where the retention playbook is.


/* ---------------------------------------------------------------------------
   Q42. The one-page executive summary
   > CHRO / leadership. If only one query from this file survived, this one.
--------------------------------------------------------------------------- */
SELECT 'Total employees' AS metric,
       FORMAT(COUNT(*), 0) AS value,
       'Workforce size' AS why_it_matters
FROM employees
UNION ALL
SELECT 'Attrition rate', CONCAT(ROUND(100 * AVG(attrition_flag), 2), '%'),
       'THE headline HR metric' FROM employees
UNION ALL
SELECT 'Leavers', FORMAT(SUM(attrition_flag), 0),
       'People lost in this snapshot' FROM employees
UNION ALL
SELECT 'Monthly payroll', CONCAT('$', FORMAT(SUM(monthly_income), 0)),
       'Cost base' FROM employees
UNION ALL
SELECT 'Payroll lost to attrition',
       CONCAT('$', FORMAT(SUM(CASE WHEN attrition_flag=1 THEN monthly_income END), 0)),
       'Monthly salary walking out the door' FROM employees
UNION ALL
SELECT 'Worst department',
       (SELECT CONCAT(department, ' (', ROUND(100*AVG(attrition_flag),1), '%)')
        FROM employees GROUP BY department ORDER BY AVG(attrition_flag) DESC LIMIT 1),
       'Where retention budget goes first' FROM DUAL
UNION ALL
SELECT 'Worst job role',
       (SELECT CONCAT(job_role, ' (', ROUND(100*AVG(attrition_flag),1), '%)')
        FROM employees GROUP BY job_role ORDER BY AVG(attrition_flag) DESC LIMIT 1),
       'Highest-risk role' FROM DUAL
UNION ALL
SELECT 'Overtime attrition',
       (SELECT CONCAT(ROUND(100*AVG(attrition_flag),1), '% vs ',
               (SELECT ROUND(100*AVG(attrition_flag),1) FROM employees WHERE over_time='No'),
               '% without')
        FROM employees WHERE over_time = 'Yes'),
       'STRONGEST controllable driver' FROM DUAL
UNION ALL
SELECT 'First-year attrition',
       (SELECT CONCAT(ROUND(100*AVG(attrition_flag),1), '%')
        FROM employees WHERE years_at_company <= 1),
       'Onboarding is the biggest single gap' FROM DUAL
UNION ALL
SELECT 'On overtime now',
       CONCAT(FORMAT(SUM(over_time_flag), 0), ' (',
              ROUND(100*AVG(over_time_flag), 1), '%)'),
       'Size of the controllable exposure' FROM employees
UNION ALL
SELECT 'Promotion overdue (3+ yrs)',
       CONCAT(FORMAT(SUM(promotion_overdue), 0), ' (',
              ROUND(100*AVG(promotion_overdue), 1), '%)'),
       'Career stagnation exposure' FROM employees;

/* Next: SQL/05_advanced_analysis.sql */
