# Pre-registration: testing the merit explanation of my salary gap

*Written 2026-12-03, before any of the analyses below was run. It extends "Applying the University's
Salary Anomaly Screen to My Salary" (`anomaly_report.tex`, 29 November 2026) for use in a grievance.*

## What is already known, and what this document fixes

The gaps between my salary and the screen's predictions (Tables 1, 3 and 5 of the November report)
and the break-even ratings derived from them are already published in that report. Analyses 1 and 2
below are deterministic transformations of those known gaps with external coefficients, so they cannot
be run blind. Pre-registration fixes the specification set, the coefficients, the peer values and
the decision rules. It does not make the outcome unknown. Analyses 3 and 4 produce numbers that have not
been computed.

**Rules.**

1. Every specification listed here is reported, whether or not it flags my salary.
2. Any specification added after results are seen is labelled **post hoc** in the report and in this
   file's change log. Nothing listed here is dropped.
3. If an input listed here is missing, the analysis that needs it stops and the missing input is
   listed. No value is guessed.
4. Privacy rules are as before: no colleague names or identifiers in any output. Colleague-level
   data stay in `data/private/` (gitignored). Public outputs contain only my own figures and anonymous totals.
5. Everything is built by `make anomaly`, and `make anomaly-verify` must stay byte-identical.

## Sources (archived with SHA-256 in `data/raw/documents_manifest.csv`)

| Key | Document | Used for |
|---|---|---|
| WG2016 | Salary Anomaly Working Group, *Analysis & Findings* (26 May 2016), FAUW site | Context only: its R coefficient ($26,097.98, May 2015 dollars), OPA coefficient ($3,664.14) and merit by rank (Table 10). Not an input to any decision rule. |
| WG2020 | Salary Anomaly Working Group, *Analysis and Findings* (26 Feb 2021), already archived | Table 4: R coefficient $27,711.54; OPA coefficient $3,881.91 (May 1 2020 dollars) |
| SAWG2024 | 2023–24 SAWG, *Report on Faculty Salary Anomalies by Race and Indigenous Identity* (1 Sep 2024) | Table 5.6 (average R by rank and Faculty); Table 5.7 (OPA distribution by rank); Table 5.8 (OPAs by Faculty, context); Table 5.9 (SIU-value shares by Faculty); Table 6 (R $24,822; OPA $3,953). Its data are salaries as of 1 May 2020 (Section 3.1), so its coefficients are also in 2020 dollars. |
| S2018 | Memorandum of Salary Settlement 2018–2021 | Scale: 2.00% (1 May 2018), 2.15% (2019), 2.15% (2020) |
| S2021 | Memorandum of Salary Settlement 2021–2024 | Scale: 1.00% (1 May 2021, 2022, 2023) |
| FAUW2024 | FAUW arbitration brief (18 March 2024), Appendix A.14 | Scale including the 2023 Bill 124 reopener: 1% (2021), 3% (2022), 2% (2023). The reopener addendum itself is behind a UW login and is not archived. |
| A2024 | Arbitration award 2024–2027 (Burkett) and the FAUW floors/thresholds page | Scale: 4.7% (1 May 2024), 3.6% (1 May 2025), 2.6% (1 May 2026); structure +3% in 2024 |
| FT | FAUW, *Faculty salary floors and thresholds* (retrieved 2026-12-03) | Floors, T1, T2 and SIU by year, 2015–2026 |
| MoA | Memorandum of Agreement, UW Secretariat (current as of 1 May 2026) | Articles 13.2.2, 13.3.2, 13.3.3(a)–(e), 13.4.1–13.4.3, 13.5.2–13.5.5 |

Earlier MoA versions may differ in detail from the 2026 text. Where a rule matters, the report says
which version was used.

## Common definitions

- **My average R.** My 2014–2020 average R is 1.4643 (seven annual entries: 1.25, then 1.5 six times,
  from `data/private/subject_wg2020.csv`), reported as 1.46. Sensitivity: 1.45 (five evaluations).
- **Coefficients (merit, OPA).**
  - **C20:** WG2020 Table 4, R $27,711.54, OPA $3,881.91.
  - **C20-25:** C20 × the cumulative scale increase from 1 May 2020 to 1 May 2025. The WG2020 data
    are salaries on 1 May 2020, which already include the 2.15% increase effective that day. So the
    factor is (1.01)(1.03)(1.02)(1.047)(1.036), the increases effective 1 May 2021–2025, with 2022 and
    2023 including the reopener (FAUW2024). Sensitivity: also include the 1 May 2020 increase (×1.0215).
  - **C24:** SAWG2024 Table 6, R $24,822, OPA $3,953, as published (unscaled). Its data are also 2020
    salaries; the report says so.
- **Flag rule:** fitted − actual > $5,000 and actual < 90% of fitted.

## Analysis 1. Ceiling test on merit

**Specifications.** Every row of Table 1 (`tab:subject`: S1 main, (i)–(viii) including (iii-b); S2
main, (i)–(viii)), Table 3 (`tab:rank`: years in rank, uncensored, recent-promotion indicator) and
Table 5 (`tab:cs`: the promotion-group specifications with the Mathematics group term), with each of
C20, C20-25 and C24. That is 29 specifications × 3 coefficients.

**Quantities, per specification and coefficient.**

- Break-even R = gap ÷ R coefficient.
- Required peer average R = 1.4643 + break-even R.
- Maximum gap merit can explain = R coefficient × (2.0 − 1.4643), i.e. if every peer averaged the cap of 2.0.
- Gap left over = gap − maximum (shown as 0 if negative).

**Decision rule.** Under a specification and coefficient, merit alone *cannot* account for the gap if
the required peer average exceeds 2.0, the cap. A second, softer line is the highest average R
reported for any rank in any Faculty in SAWG2024 Table 5.6 (1.76, Arts Professors). Results are
reported as counts of specifications above 2.0 and above 1.76 for each coefficient, plus the main
specifications in full. If the required peer average is 2.0 or below, the report says that merit
could account for the gap under that specification.

**Presentation.** One table (main specifications in full; counts for the rest), plus two or three
plain sentences.

## Analysis 2. Best case for the University

**Specifications.** Three main predictions: Faculty of Health (S1_main); Faculty of Health with the
recent-promotion indicator (S1_x_recent); promotion group (S2_main). Each is crossed with C20,
C20-25 and C24 (R and OPA coefficients from the same source), and with two peer-R choices:

- **Rank-specific:** SAWG2024 Table 5.6, Health, for the rank used in the prediction. All three
  predictions use my 2025 rank, Professor, so this is 1.70. (Associate, 1.58, applies only if a
  prediction uses Associate rank; none of these three does.)
- **Unit average:** 1.60, for comparison.

**Peer OPAs.** The mean of the SAWG2024 Table 5.7 distribution for the rank used: Σ k × p(k), k = 0–6.
For Professor this uses the Professor column. My OPAs = 0. Table 5.7 is University-wide; the Health
average across ranks (Table 5.8, 0.78) is reported as context.

**Adjustment.** R coefficient × (peer R − 1.4643) + OPA coefficient × (peer OPAs − 0), subtracted
from the prediction. Report adjusted prediction, actual/adjusted, gap, and flag (two-part rule) for
all 18 rows.

**Stated caveat (goes in the text).** The screen's models were fitted without merit and OPA terms, so
rank, years since hire and lag already absorb part of what merit explains. Adding the terms back
double-counts that part. This overstates the University's case and is conservative for me.

## Analysis 3. Counterfactual salary path

**Model (MoA 13.2.2, 13.3, 13.4).** For each salary year beginning 1 May t, starting from my
starting salary:

base_t = base_{t−1} × (1 + scale_t) + selective_t + OPA_t + other_t

- scale_t from the settlements above.
- selective_t = v_t × adjusted R_t × proration_t. adjusted R follows 13.3.3(a): actual R if salary <
  T1; −0.75 between T1 and T2; −1.25 at or above T2; never below 0. Feathering (13.3.3(c)) is
  applied if a threshold is crossed. Thresholds are those for my rank effective 1 May t, compared
  with the post-scale salary. Proration: 13.4.3 for unpaid leave; 13.4.2, full increases for
  parental leave.
- v_t = the Faculty of Health dollar value of an adjusted R of 1.0 in year t (13.3.3(b)). Source, in
  this order of preference:
  1. stated in my salary letters (if provided);
  2. backed out from my own actual selective increases: (actual increase − scale) ÷ adjusted R;
  3. the public approximation v_t = SIU_t × P_H ÷ Rbar_adj, where P_H = 0.25 + 0.25 × (share below T2) +
     0.5 × (share below T1), from SAWG2024 Table 5.9 Health shares (0.02 / 0.25 / 0.73), and
     Rbar_adj = 1.61 (Table 5.6 Health average) − 0.75 × 0.25 − 1.25 × 0.02.
- OPA_t = one SIU_t per award (13.3.3(e)).
- other_t = promotion floor adjustments (if my salary is below the new rank's floor) and any
  anomaly or special increases shown in my records.

**Validation.** Replay my actual base salary from hire to 1 May 2025 from my actual yearly R, using
v_t from source 3 (public parameters only), and separately from source 1 if available. Report the
difference from my actual 1 May base salary in every year and in 2025, in dollars and percent. The
replay counts as validated if the 2025 difference is within ±2%. If it is not, the counterfactuals
still use the best available v_t (order above). The report states the validation result either way.

**Counterfactuals.** Change one thing at a time, in this fixed order:

- **(a) Parental leave excluded from the rating (MoA 13.5.4(a)).** The rating(s) whose evaluation
  period includes May–July 2022 are replaced by the average of my three previous non-leave years
  (13.5.4(b)(2)), for every salary year those ratings govern. If you supply a documented alternative
  (for example, a re-evaluation), it is reported as a labelled alternative. If (a) lowers my salary,
  it is reported as a negative value.
- **(b) Unit average.** Each year's R that is below 1.60 is set to 1.60; years at or above are unchanged.
- **(c) Health rank-specific averages.** Each year's R is set to the SAWG2024 Table 5.6 Health average
  for my rank that year (Assistant 1.52, Associate 1.58, Professor 1.70). This applies in both
  directions, so a year above the average is lowered. (c) is an alternative to (b), not an addition.
- **(d) Expected OPAs.** Expected count = the SAWG2024 Table 5.7 mean for Associate Professor (my rank
  on 1 May 2020, the table's date). It is placed in the salary year after my highest-rated evaluation
  year in 2014–2020, taking the latest year if tied, as a fractional award of that many SIUs.
  Sensitivity: add the MoA-implied average award rate for 2021–2025 (the OPA fund is 10% of the
  pool, so 0.1 × P_H awards per member-year). OPA eligibility requires a top-20% rating in the unit,
  which the report notes.
- **(e) The 1.60 target.** Under 13.3.3(b), v_t = Faculty pool ÷ sum of adjusted ratings. Holding the
  mean rating down raises v_t in proportion, so the target does not change the dollars available.
  It affects a person only through their rating relative to others. Isolating it needs the
  rating distribution with and without the target, which is not available. Unless you provide such
  data, (e) is reported as not isolable, with this reason.

**Cumulative chains (fixed order).** Chain 1: a → a+b → a+b+d. Chain 2: a → a+c → a+c+d.

**Outputs, for each counterfactual alone and for each chain step:** the 1 May 2025 base-salary
difference, and cumulative pay lost through 30 November 2026. Pay lost is the monthly base difference
× the paid fraction (85% during sabbatical; your stated pay fraction during other leaves). After 1 May
2025 the difference is carried forward with scale increases only (2.6% on 1 May 2026). No interest,
pension or tax effects are included.

**Inputs needed from you:** see "Missing inputs" below.

## Analysis 4. Half-year promotion pay

**Who.** Colleagues whose disclosed title rank in the 2025 list differs from the 2024 list
(promotion year 2025, source "exact"), excluding me. UW promotions take effect 1 July, so their 2025
pay includes about six months at the earlier rank. This covers promotions to any rank. Colleagues whose
2025 rank cannot be dated this way ("interval" or "hire" sources) are not counted as 2025 promotees.

**Corrections, applied to S1_main, S1_x_recent and S2_main:**

- **(a) Drop:** refit without the 2025 promotees.
- **(b) Annualize:** for each 2025 promotee with a 2024 disclosed salary, A = 2024 salary × 1.036 (the
  May 2025 scale), and the Jul–Dec rate B = 2 × (2025 paid) − A. B replaces the 2025 salary. Those
  without a 2024 salary keep their paid figure, and their number is reported. A ignores the May 2025
  selective increase and the Jan–Apr months at the 2024 scale; the report says so.

**Report.** Fitted, actual/fitted, gap, flag and break-even R (C20) for each, alongside the existing
main results, in the promotion-group results. Also counts of 2025 promotees dropped or annualized per fit.

## Report changes

- New section "Testing the Merit Explanation" (analyses 1 and 2).
- New section "What Each Claim Is Worth" (analysis 3), once its inputs are supplied.
- Analysis 4 folded into the promotion-group results.
- Summary rewritten to lead with the ceiling-test result, whatever it shows.

## Missing inputs (analysis 3)

Analysis 3 does not run until these are supplied (in `data/private/`):

1. My actual R for each evaluation year from 2014 to the latest, and which salary year (1 May) each
   rating governed (biennial cycle).
2. My base salary on 1 May of each year from hire to 2025, my start date and starting salary, and
   any promotion, floor, anomaly or other special increases with their dates.
3. Every leave: type, start and end dates, and the pay fraction (the parental leave May–July 2022;
   the 2025 sabbatical; any other, e.g. the leave reflected in the 2021 disclosure).
4. The Faculty dollar value of an adjusted R of 1.0 for each year, if your salary letters state it.
5. The unit or Faculty average R by year, if known.
6. Any OPAs (confirmed 0 to 2020; confirm for 2021–2025).
7. For (a): which rating(s) covered May–July 2022, and any documented alternative rating.

## Change log

- 2026-12-03: initial version, committed before any analysis was run.
- 2026-12-03, implementation note (not a change of specification): in analysis 4(a) for the promotion
  group, the model's existing rule that academic groups with fewer than three people are pooled into
  "Other" is re-applied after the 2025 promotees are dropped. The first run had kept the pooling of
  the full sample; the independent numpy refit in `anomaly_check.py` disagreed, and the R code was
  corrected to match the stated model. Uncorrected, the result was 89.6% of prediction (flagged);
  corrected, 90.2% (not flagged). The corrected value is reported.
- 2026-12-03, implementation notes for analysis 3 (not changes of specification). These choices were
  coded before the first run and none was changed after the results were seen:
  - v_t: source 1 is not available (no salary letters). Source 2 (my own increases, decomposed with the
    scale as paid on the date: 1% in 2022 and 2023 before the reopener) is used for 2019--2025, the years
    with Workday records. Source 3 (public approximation) is used for 2015--2018, where my increases
    cannot be decomposed. Validation uses source 3 in every year, as specified.
  - Each evaluation year's rating governs the increase of the following 1 May; my first increase
    (1 May 2015) is prorated by 4/12 for September--December 2014 (MoA 13.4.3, quoted from the archived
    MoA).
  - Inputs used: starting salary $87,000 and start date 1 September 2014 (the Dean's offer emails,
    February 2014; start date confirmed by me); Workday compensation events 1 May 2019 to 1 May 2026;
    promotions on 1 July 2019 and 1 July 2025 with no increase (my statement); the 2015--2018 settlement
    (a scan; read by OCR, text archived).
  - (c) uses my rank on 1 May of the salary year. (d)'s sensitivity is applied to salary years 2021--2025.
  - Leave dates and pay fractions have not been supplied, so pay lost is reported as a range: every month
    at full pay, and the largest reduction for the parental leave (May--July 2022 at no pay) and the
    sabbatical (eight months at 85%).
- 2026-12-03, post hoc (added after seeing the validation result, labelled as such in the report): the
  pre-registered validation from hire missed by more than 2%. A second replay from my documented 1 May
  2018 base, with the same public v_t, is reported alongside it.
