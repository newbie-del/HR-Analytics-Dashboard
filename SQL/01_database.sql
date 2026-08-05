/* ============================================================================
   HR ANALYTICS  |  01 - DATABASE & SCHEMA
   ----------------------------------------------------------------------------
   Purpose : Create the database and the employee table that every later script
             queries.
   Engine  : MySQL 8.0+
   Run     : mysql -u root -p < "SQL/01_database.sql"

   DESIGN DECISIONS
   ----------------
   1. ONE TABLE, NOT A STAR SCHEMA.
      This is a 1,470-row point-in-time HR snapshot at one row per employee.
      A fact/dimension split would add joins and maintenance for zero benefit
      at this scale. Normalising Department into its own table to save 1,470
      short strings is the kind of "best practice" that costs more than it
      returns. If this became a monthly snapshot fact table, that changes.

   2. ENUM FOR CLOSED CATEGORY SETS.
      Department, Attrition, OverTime and similar have a genuinely fixed
      domain. ENUM makes a bad INSERT fail loudly instead of silently
      introducing "Sales " as a fourth department, which is exactly how a
      headcount report starts disagreeing with itself.

   3. GENERATED COLUMNS FOR DERIVED FLAGS.
      attrition_flag, age_band and salary_slab are STORED GENERATED columns.
      They cannot drift out of sync with their source column, and they can be
      indexed - which a view cannot. The definition lives in exactly one place.

   4. SURVEY SCORES STAY NUMERIC, WITH LOOKUP TABLES FOR LABELS.
      Storing "3 High" as text would prevent AVG() and ORDER BY from working
      correctly. The numeric code is the truth; the label is joined when a
      human needs to read it.
============================================================================ */

DROP DATABASE IF EXISTS hr_analytics;

CREATE DATABASE hr_analytics
    DEFAULT CHARACTER SET utf8mb4
    DEFAULT COLLATE utf8mb4_0900_ai_ci;

USE hr_analytics;


/* ============================================================================
   1. MAIN EMPLOYEE TABLE
   ============================================================================ */
DROP TABLE IF EXISTS employees;

CREATE TABLE employees (
    -- ---- Identity ---------------------------------------------------------
    employee_number             INT UNSIGNED    NOT NULL,
        -- The natural key. Verified unique in Python before load, so no
        -- surrogate key is needed - adding one would be ceremony.

    -- ---- Demographics -----------------------------------------------------
    age                         TINYINT UNSIGNED NOT NULL,
    gender                      ENUM('Male','Female')            NOT NULL,
    marital_status              ENUM('Single','Married','Divorced') NOT NULL,
    distance_from_home          TINYINT UNSIGNED NOT NULL COMMENT 'miles',

    -- ---- Education --------------------------------------------------------
    education                   TINYINT UNSIGNED NOT NULL COMMENT '1-5 ordinal',
    education_field             VARCHAR(40)      NOT NULL,

    -- ---- Role & organisation ---------------------------------------------
    department                  ENUM('Sales','Research & Development',
                                     'Human Resources')          NOT NULL,
    job_role                    VARCHAR(40)      NOT NULL,
    job_level                   TINYINT UNSIGNED NOT NULL COMMENT '1-5 seniority',
    business_travel             ENUM('Non-Travel','Travel Rarely',
                                     'Travel Frequently')        NOT NULL,

    -- ---- Compensation -----------------------------------------------------
    monthly_income              DECIMAL(10,2)    NOT NULL,
        -- DECIMAL, never FLOAT. Payroll totals must reconcile to the cent;
        -- binary floating point does not.
    percent_salary_hike         TINYINT UNSIGNED NOT NULL,
    stock_option_level          TINYINT UNSIGNED NOT NULL COMMENT '0-3',
    daily_rate                  SMALLINT UNSIGNED NOT NULL,
    hourly_rate                 SMALLINT UNSIGNED NOT NULL,
    monthly_rate                SMALLINT UNSIGNED NOT NULL,

    -- ---- Tenure & experience ---------------------------------------------
    total_working_years         TINYINT UNSIGNED NOT NULL,
    years_at_company            TINYINT UNSIGNED NOT NULL,
    years_in_current_role       TINYINT UNSIGNED NOT NULL,
    years_since_last_promotion  TINYINT UNSIGNED NOT NULL,
    years_with_curr_manager     TINYINT UNSIGNED NOT NULL,
    num_companies_worked        TINYINT UNSIGNED NOT NULL,
    training_times_last_year    TINYINT UNSIGNED NOT NULL,

    -- ---- Survey scores (1-4 ordinals) ------------------------------------
    job_satisfaction            TINYINT UNSIGNED NOT NULL,
    environment_satisfaction    TINYINT UNSIGNED NOT NULL,
    relationship_satisfaction   TINYINT UNSIGNED NOT NULL,
    job_involvement             TINYINT UNSIGNED NOT NULL,
    work_life_balance           TINYINT UNSIGNED NOT NULL,
    performance_rating          TINYINT UNSIGNED NOT NULL,

    -- ---- Behaviour & TARGET ----------------------------------------------
    over_time                   ENUM('Yes','No') NOT NULL,
    attrition                   ENUM('Yes','No') NOT NULL
                                COMMENT 'TARGET VARIABLE',

    -- ---- Generated columns -----------------------------------------------
    -- STORED (not VIRTUAL) so they can carry an index. An attrition rate is
    -- just AVG(attrition_flag), which is why this flag exists at all.
    attrition_flag  TINYINT UNSIGNED
        GENERATED ALWAYS AS (IF(attrition = 'Yes', 1, 0)) STORED,
    over_time_flag  TINYINT UNSIGNED
        GENERATED ALWAYS AS (IF(over_time = 'Yes', 1, 0)) STORED,

    -- Business rule encoded ONCE: 3+ years without promotion is the HR review
    -- trigger. Every query that mentions "overdue" now agrees by construction.
    promotion_overdue TINYINT UNSIGNED
        GENERATED ALWAYS AS (IF(years_since_last_promotion >= 3, 1, 0)) STORED,

    age_band VARCHAR(10) GENERATED ALWAYS AS (
        CASE WHEN age <= 25 THEN '18-25'
             WHEN age <= 35 THEN '26-35'
             WHEN age <= 45 THEN '36-45'
             WHEN age <= 55 THEN '46-55'
             ELSE                '56+'
        END) STORED,

    salary_slab VARCHAR(10) GENERATED ALWAYS AS (
        CASE WHEN monthly_income <  3000 THEN '<3K'
             WHEN monthly_income <  6000 THEN '3K-6K'
             WHEN monthly_income < 10000 THEN '6K-10K'
             WHEN monthly_income < 15000 THEN '10K-15K'
             ELSE                             '15K+'
        END) STORED,

    tenure_band VARCHAR(10) GENERATED ALWAYS AS (
        CASE WHEN years_at_company <=  1 THEN '0-1 yr'
             WHEN years_at_company <=  3 THEN '2-3 yrs'
             WHEN years_at_company <=  5 THEN '4-5 yrs'
             WHEN years_at_company <= 10 THEN '6-10 yrs'
             ELSE                              '10+ yrs'
        END) STORED,

    PRIMARY KEY (employee_number),

    -- ---- Integrity guards -------------------------------------------------
    -- These encode the validity rules proven in Python. A future load that
    -- violates one fails at the door rather than corrupting a report.
    CONSTRAINT chk_age          CHECK (age BETWEEN 18 AND 65),
    CONSTRAINT chk_income       CHECK (monthly_income > 0),
    CONSTRAINT chk_job_sat      CHECK (job_satisfaction BETWEEN 1 AND 4),
    CONSTRAINT chk_env_sat      CHECK (environment_satisfaction BETWEEN 1 AND 4),
    CONSTRAINT chk_wlb          CHECK (work_life_balance BETWEEN 1 AND 4),
    CONSTRAINT chk_perf         CHECK (performance_rating BETWEEN 1 AND 4),
    CONSTRAINT chk_education    CHECK (education BETWEEN 1 AND 5),
    CONSTRAINT chk_job_level    CHECK (job_level BETWEEN 1 AND 5),
    CONSTRAINT chk_stock        CHECK (stock_option_level BETWEEN 0 AND 3),
    -- Cross-field logic: role tenure cannot exceed company tenure, and
    -- company tenure cannot exceed the whole career. Verified 0 violations.
    CONSTRAINT chk_role_tenure  CHECK (years_in_current_role <= years_at_company),
    CONSTRAINT chk_promo_tenure CHECK (years_since_last_promotion <= years_at_company),
    CONSTRAINT chk_mgr_tenure   CHECK (years_with_curr_manager <= years_at_company),
    CONSTRAINT chk_career       CHECK (years_at_company <= total_working_years)
) ENGINE = InnoDB
  COMMENT = 'One row per employee. IBM HR Attrition snapshot, point-in-time.';


/* ============================================================================
   2. LOOKUP TABLES for the ordinal survey codes
   ----------------------------------------------------------------------------
   Why bother: "job_satisfaction = 1" is meaningless in a report handed to a
   line manager. These tables turn a code into "1 Low" at query time while
   keeping the numeric column available for AVG() and ORDER BY.
============================================================================ */
DROP TABLE IF EXISTS satisfaction_scale;
CREATE TABLE satisfaction_scale (
    score TINYINT UNSIGNED PRIMARY KEY,
    label VARCHAR(20) NOT NULL
) ENGINE = InnoDB;
INSERT INTO satisfaction_scale VALUES
    (1,'1 Low'), (2,'2 Medium'), (3,'3 High'), (4,'4 Very High');

DROP TABLE IF EXISTS education_scale;
CREATE TABLE education_scale (
    score TINYINT UNSIGNED PRIMARY KEY,
    label VARCHAR(20) NOT NULL
) ENGINE = InnoDB;
INSERT INTO education_scale VALUES
    (1,'1 Below College'), (2,'2 College'), (3,'3 Bachelor'),
    (4,'4 Master'), (5,'5 Doctor');

DROP TABLE IF EXISTS worklife_scale;
CREATE TABLE worklife_scale (
    score TINYINT UNSIGNED PRIMARY KEY,
    label VARCHAR(20) NOT NULL
) ENGINE = InnoDB;
INSERT INTO worklife_scale VALUES
    (1,'1 Bad'), (2,'2 Good'), (3,'3 Better'), (4,'4 Best');

DROP TABLE IF EXISTS performance_scale;
CREATE TABLE performance_scale (
    score TINYINT UNSIGNED PRIMARY KEY,
    label VARCHAR(20) NOT NULL
) ENGINE = InnoDB;
INSERT INTO performance_scale VALUES
    (1,'1 Low'), (2,'2 Good'), (3,'3 Excellent'), (4,'4 Outstanding');


/* ============================================================================
   3. INDEXES
   ----------------------------------------------------------------------------
   Each index below serves a named group of queries in 04_business_analysis.sql.
   At 1,470 rows MySQL would scan the table happily, so these are here for
   correct habit and to keep the plans clean as the table grows - not because
   this dataset needs them. Indexing every column "to be safe" would be the
   wrong instinct: each one costs write time and storage.
============================================================================ */

-- Departmental and role-level attrition roll-ups (the most common query shape).
-- attrition_flag is trailing so the index can satisfy AVG() directly.
CREATE INDEX idx_dept_attrition   ON employees (department, attrition_flag);
CREATE INDEX idx_role_attrition   ON employees (job_role, attrition_flag);

-- Overtime is the strongest driver, so it is queried constantly.
CREATE INDEX idx_overtime         ON employees (over_time_flag, attrition_flag);

-- Segment slicing for the dashboard and the driver-ranking queries.
CREATE INDEX idx_age_band         ON employees (age_band, attrition_flag);
CREATE INDEX idx_tenure_band      ON employees (tenure_band, attrition_flag);
CREATE INDEX idx_salary_slab      ON employees (salary_slab, attrition_flag);

-- Compensation analysis: pay benchmarked within job level.
CREATE INDEX idx_level_income     ON employees (job_level, monthly_income);

-- Satisfaction driver analysis.
CREATE INDEX idx_job_satisfaction ON employees (job_satisfaction, attrition_flag);
CREATE INDEX idx_worklife         ON employees (work_life_balance, attrition_flag);

-- Promotion / stagnation analysis.
CREATE INDEX idx_promotion        ON employees (promotion_overdue, years_since_last_promotion);

-- Retention watch-list build (multi-factor risk scan).
CREATE INDEX idx_retention_scan   ON employees (attrition_flag, over_time_flag,
                                                job_satisfaction, stock_option_level);


/* ============================================================================
   4. LOADING THE DATA
   ----------------------------------------------------------------------------
   Load the Python-cleaned CSV. Generated columns are NOT in the column list -
   MySQL computes them, and naming them here would raise error 3105.

   If LOAD DATA LOCAL INFILE is blocked:
       SET GLOBAL local_infile = 1;      -- then reconnect with --local-infile=1
============================================================================ */
LOAD DATA LOCAL INFILE 'D:/DA-projects/HR-Analytics-Dashboard/Dataset/HR Employee Data - Cleaned.csv'
INTO TABLE employees
FIELDS TERMINATED BY ','
       OPTIONALLY ENCLOSED BY '"'
LINES  TERMINATED BY '\n'
IGNORE 1 ROWS
-- The cleaned CSV carries extra derived columns that duplicate the generated
-- ones. They are read into throwaway @variables so the file loads unchanged
-- and MySQL remains the single source of truth for every derived value.
(age, attrition, business_travel, daily_rate, department, distance_from_home,
 education, education_field, employee_number, environment_satisfaction, gender,
 hourly_rate, job_involvement, job_level, job_role, job_satisfaction,
 marital_status, monthly_income, monthly_rate, num_companies_worked, over_time,
 percent_salary_hike, performance_rating, relationship_satisfaction,
 stock_option_level, total_working_years, training_times_last_year,
 work_life_balance, years_at_company, years_in_current_role,
 years_since_last_promotion, years_with_curr_manager,
 @EducationLabel, @EnvironmentSatisfactionLabel, @JobInvolvementLabel,
 @JobSatisfactionLabel, @RelationshipSatisfactionLabel, @WorkLifeBalanceLabel,
 @PerformanceRatingLabel, @AttritionFlag, @OverTimeFlag, @AgeBand,
 @SalarySlab, @TenureBand, @DistanceBand, @PromotionOverdue,
 @IncomeVsLevelMedian, @BelowLevelMedian);


/* ============================================================================
   5. VERIFY THE LOAD
============================================================================ */
SELECT
    COUNT(*)                                       AS rows_loaded,      -- 1470
    COUNT(DISTINCT employee_number)                AS unique_employees, -- 1470
    SUM(attrition_flag)                            AS leavers,          -- 237
    ROUND(100 * AVG(attrition_flag), 2)            AS attrition_pct,    -- 16.12
    ROUND(SUM(monthly_income), 2)                  AS total_payroll,    -- 9559309
    ROUND(AVG(monthly_income), 2)                  AS avg_income,
    MIN(age) AS min_age, MAX(age) AS max_age,
    COUNT(DISTINCT department)                     AS departments,      -- 3
    COUNT(DISTINCT job_role)                       AS job_roles         -- 9
FROM employees;

-- Confirm the generated columns computed correctly
SELECT age_band, salary_slab, tenure_band, COUNT(*) AS n
FROM employees
GROUP BY age_band, salary_slab, tenure_band
ORDER BY age_band, salary_slab
LIMIT 10;

SHOW INDEX FROM employees;

/* Next: SQL/02_data_cleaning.sql */
