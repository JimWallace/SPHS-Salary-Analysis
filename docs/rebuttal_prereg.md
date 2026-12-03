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

# Follow-up analyses: why I sit below Professors in my unit

*Added 2026-12-03, before any of analyses F1–F5 was run. The salary replay of analysis 3 is the
engine throughout (same v_t, scale, proration, threshold and leave rules; same inputs unless stated).*

## Rating-scale facts fixed before running (MoA, 2026 text)

- 13.5.3: teaching, scholarship and service are each rated 0.0–2.0 in steps of 0.25.
- 13.5.5(a): "The overall rating (R) for each Member shall be computed as the weighted average of the
  individual ratings". Under my weights (40/40/20), overall R moves in steps of 0.05, not 0.25. So a
  value such as 1.60 **is** attainable: one component step (teaching 1.5→1.75) gives
  0.4(1.75) + 0.4(1.5) + 0.2(1.5) = 1.60. In this section "grid" means the set {0.00, 0.05, …, 2.00}
  of overall ratings that 40/40/20 can produce; "component step" means one component moved by 0.25.
- 13.5.5(a), biennial members: the rating for a non-review year equals the rating of the previous
  review year. A two-year review therefore governs the two salary increases after it is completed.

## F1. The rating grid

Each scenario replaces my overall R in the salary years stated, with every other input as in
analysis 3. Indexing is by **salary year** (the 1 May increase the rating governs).

- **(b) Unit average, kept as pre-registered.** Labelled "unit-average target" in the report, with the
  13.5.5 note above. The request to label it "off-grid" is not applied, because 1.60 is attainable on
  the grid (it is one teaching step); the report says so. (Decision rule (b) is unchanged.)
- **(b1) One step higher throughout.** Every salary year from 2016 on uses 1.75 instead of 1.5; salary
  year 2015 uses 1.5 instead of 1.25. "One step" = all three components +0.25 (overall +0.25).
- **(b2) 1.75 from the year my record first matched Health Associate-rank component means.**
  Runs only if a source gives Health (or SPHS) **component** means by rank and my component ratings
  are supplied for the years before 2021. SAWG2024 Table 5.6 reports overall R only. The start year
  is the first evaluation year in which each of my three components is at or above the corresponding
  mean; the report states the year and the evidence. If either input is missing, (b2) is reported as
  not run, with the reason.
- **(b3) Teaching reconsideration.** Teaching 1.75 instead of 1.5 for the 2023–2024 review (the
  27 March 2025 reconsideration request), giving overall 1.60 in each salary year that review governs.

**OPA eligibility (modelled).** The unit's rating distribution is not available, so the top-20% cut is
approximated from the SPHS rank means in Appendix Q of my grievance (Professor 1.69, Associate 1.56,
Assistant 1.64; my figures, the appendix is not archived) and SAWG2024 Tables 5.6–5.8:
- A year is **eligible** if my counterfactual overall R ≥ 1.75 (the first grid value above every
  SPHS rank mean by at least 0.05). Sensitivity: ≥ 1.85.
- Awards in eligible years, three variants: **none**; **expected**, 0.1 × P_H ÷ 0.2 = 0.43 SIU per
  eligible year (the OPA fund is 10% of the pool, concentrated on the top 20%); **upper**, one SIU
  per eligible year. Awards are added in the salary year after the eligible evaluation year.
- Context reported beside it: Table 5.7 Associate mean 0.57 awards (to 2020), Table 5.8 Health 57% with
  none, mean 0.78.

**Outputs.** For each of (b), (b1), (b2), (b3), with and without each award variant: the 1 May 2025
base difference and pay lost to 30 November 2026, as a range (as in analysis 3).

## F2. Comparator paths

**Who.** The two same-day comparators (named in my grievance; Comparator A and B in public outputs), and the Appendix N cohort
comparators (three people, not named in any public output). Inputs: their disclosed salaries 2011–2025
(archived disclosure files) and public role information gathered under the existing protocol.

**Rules.**
1. **Bases from disclosures.** paid(y) ≈ B(y−1)/3 + 2B(y)/3. Each chain is anchored at its first
   disclosed year by B = paid (assumes no increase in that year); the anchor error halves each year,
   so the first two inferred years of every chain are reported as low-confidence and excluded from the
   decomposition's rating term (their difference goes to the starting-base term).
2. **Missing years** (e.g. a year not disclosed): the chain restarts at the next disclosed year with
   rule 1. Increases spanning the gap are not inferred.
3. **Administrative stipends.** A year with a known stipend (a publicly documented administrative or
   chair role) is excluded from inference: the increases into and out of the stipend period are not
   inferred and the chain restarts after it. Canada Research Chairs are treated as a stipend year only
   if a public source says a stipend is paid as salary; otherwise noted but kept.
4. **Inferred rating.** For each clean year, grid R ∈ {0.00, …, 2.00} and OPA ∈ {0, 1} are chosen to
   minimise |residual|, where increase = B(t−1) × scale_t + v_t × adjusted R × 1 + OPA × SIU_t +
   residual. Adjusted R follows 13.3.3(a) at that person's rank's T1/T2 (FT page); above T1 the
   inferred R is adjusted R + 0.75 (+1.25 above T2), and an adjusted R of 0 is reported as
   "≤ threshold, not identifiable". OPA = 1 is chosen only if no OPA = 0 fit has |residual| ≤ 0.5 SIU.
   Promotion years add the floor rule only (UW promotions carry no increase unless below the floor).
5. **Residual flag.** |residual| > 0.5 SIU_t in a clean year is flagged. No cause is assigned.
6. **Starting salary.** Estimated as the anchor base at hire where the first disclosure is within one
   year of hire; otherwise reported as not estimable because pay was below $100,000.
7. **Decomposition of my 2025 gap to each comparator** (1 May 2025 base, annualized as in analysis 4
   where a promotion falls mid-year), over the years both of us have clean data:
   (i) **starting base**: difference at the first common clean year, compounded by scale only;
   (ii) **ratings**: Σ (R_comp − R_me) × v_t, compounded; (iii) **awards**: Σ OPA × SIU_t, compounded;
   (iv) **other**: Σ residuals (theirs minus mine), compounded. The four terms sum to the gap by
   construction; the report gives each in dollars and as a share.

**Privacy.** Inferred ratings, awards and residuals per person stay in `data/private/`. The report
shows comparisons and aggregates only (e.g. "a comparator path consistent with ratings of 1.75 in most
years"), marks only the two same-day comparators (as A and B), and gives the cohort comparators as a group.

## F3. "Rated like my comparators"

Replay my salary from hire with my R replaced, salary year by salary year, by each same-day
comparator's inferred R and OPA path (my own R in years where theirs is not inferred), then with the
mean of the two. Outputs: 1 May 2025 base difference and pay lost, as in analysis 3. Reported even if
a comparator path is lower than mine.

## F4. Zero-sum mechanics (illustration only, no decision rule)

- Value of a point: v = pool ÷ Σ adjusted R (13.3.3(b)), with a worked example.
- 1.75 vs 1.5: 16.7% more merit in every year; the 10-year compounded difference from the replay
  (salary years 2016–2025), the same quantity as (b1) without awards.
- The OPA cliff: the expected-award variant at R = 1.70 vs 1.75 (eligibility threshold above).

## F5. The 2017 increase

From the 2017 and 2018 disclosures and my documented 1 May 2018 base (Workday), deconvolve the 2016 and
2017 bases (rule 1 of F2, anchored at 2018). Report: the 2017 increase; its excess over my rules-based
increase (R = 1.5, public v); the 2016 disclosure's absence (pay < $100,000); and the 2018 residual.
**Decision rule:** the excess is "consistent with a one-time permanent adjustment" if it exceeds
0.5 SIU in salary year 2017 and no other year 2018–2025 has a residual above 0.5 SIU. The report also
states that the 2015–16 SAWG recommended individual adjustments "beginning in the spring of 2017" and
whether the size and timing fit that, without asserting that one was made. That an excess near 1 SIU
would also fit one OPA is stated (I report receiving none).

## Report changes (follow-up)

- New section "How the Rating Scale Shapes the Gap" (F1, F4).
- New section "Comparator Paths" (F2, F3, aggregated).
- F5 folded into "What Each Claim Is Worth".
- Summary updated with the on-grid counterfactuals and the "rated like my comparators" result,
  whatever they show.

## Missing inputs (follow-up)

1. (b2): a source for Health or SPHS component means by rank, and my component ratings before 2021.
2. Which salary years the 2023–2024 review governed (proposed: 1 May 2025 and 1 May 2026).
3. Leave terms: sabbatical dates and pay rate; parental-leave pay; the 2019 leave seen in the disclosure.
4. Confirmation of comparator promotion dates ("same day" = 1 July 2025) and any known roles,
   stipends, leaves or hire dates.

# Further analyses F7–F8: compression and position in rank

*Added 2026-12-03, at my request, before either was run. Neither result had been seen. Both use only public
disclosures, the FAUW floors and thresholds page, the existing model inputs and my own records. Results are
reported whether or not they help my case. Colleagues appear only in counts, ranks and quartiles, and any
subgroup statistic needs at least 5 colleagues.*

**Common definitions.**
- **Health colleague:** `in_health = 1` in `data/private/anomaly_inputs.csv` (the model inputs; people on the
  2025 disclosure list), tenure-stream professorial rank in 2025 (Assistant, Associate or Professor; not
  teaching stream, lecturer or clinical).
- **2025 pay:** disclosed 2025 pay. For colleagues whose rank changed between the 2024 and 2025 lists (2025
  promotees), it is annualized as in analysis 4(b): A = 2024 pay × 1.036 and B = 2 × 2025 pay − A, with B
  used. Without a 2024 salary, the paid figure is kept and counted. My figure is my annualized base, $162,629.
- **Later hire:** a collected (not fallback) hire year of 2015 or later. I was appointed 1 September 2014.
  Colleagues whose hire year is only the first-disclosure fallback are reported as a separate count and are
  not classified.

## F7. Salary compression

**(a) Inversion now.** Among later hires: the number whose 2025 pay is at or above mine, by 2025 rank, with
the total at each rank. **Decision rule:** "inversion present" if at least one later hire at a lower rank
(Assistant or Associate) is paid at or above my salary. The number of later-hired Professors at or above
mine is also reported.

**(b) Same career stage.** Later hires appointed as Assistant Professors in 2015–2022. For k = 3 to 11 years
after hire, compare their disclosed calendar-year pay in year (hire year + k) with my calendar-year pay in
(2014 + k), raised by the scale increases between the two years (2022 at 3% and 2023 at 2%).
- **My pay:** B(y−1)/3 + 2B(y)/3 from my bases. 2016 and 2017 come from F5's deconvolution, 2018 on from
  Workday. This leaves out the stipend and leave effects. My k = 3 year (2017) includes the unexplained 1 May
  2017 increase, which works in my favour.
- **Their pay:** a later hire missing from the year-(hire + k) list but disclosed in a later year earned under
  $100,000 that year, so is counted as paid below me. Anyone not disclosed in any later year is left out.
- **Reported:** for each k with at least 5 people, the number compared and the share paid more than me; k
  values with fewer are pooled.
- **Decision rule:** "later hires are paid more than I was at the same career stage" if that share is above
  50% for most of the k values reported.

## F8. Position within the Professor rank

Health colleagues whose 2025 rank is Professor, plus me. **Measure:** 2025 pay minus the 2025 Professor floor
($154,147), in dollars and as a percentage of the floor-to-T1 span ($154,147 to $210,854).
**Reported:**
- the number of Professors;
- my rank from the bottom;
- the quartiles of the distance above the floor;
- the number below me;
- the same for Professors promoted in 2024–2025, if at least 5 including me (otherwise only the number below
  me);
- the Spearman correlation between years in rank and distance above the floor.

**Decision rule:** "at or near the bottom of the rank" if I am among the 3 lowest or in the bottom 10%.

## F9. Gap at hire versus growth since (post hoc)

**Post hoc:** added at my request after F7's results were seen, to test the reply that later hires were "more
deserving" of their pay. Written and committed before F9 was run.

**Who.** F7(b)'s cohort (Assistant Professors appointed 2015–2022 with a collected hire year) who are
disclosed in year hire + 3 and in a later year at least two years after that (k_last ≥ 5, the latest
disclosed year up to 2025).

**Measures, for each colleague (my pay as in F7(b)):**
- **Gap at k = 3:** their pay in year hire + 3 against mine in 2017, carried forward to their year by the
  scale increases, as a percentage of mine.
- **Growth since:** annual growth from k = 3 to k_last, after removing the scale increases over the same
  calendar years. Mine is computed the same way over 2017 to 2014 + k_last. This leaves mostly merit
  increases, awards and other selective changes. Leave in their disclosed pay lowers their growth.

**Reported (only with at least 5 colleagues):** the number of colleagues, the median gap at k = 3, the median
annual growth (theirs and mine over the matching spans), and the median difference in annual growth.

**Decision rule:**
- "gap set at hire" if the median difference in annual growth is within ±0.5 percentage points a year;
- "widening after hire" if it is above +0.5;
- "narrowing after hire" if it is below −0.5.

My k = 3 year (2017) includes that year's unexplained increase, which raises my k = 3 pay and leaves my
growth after 2017 unaffected.

## F10. Inflation check on F7(b) (post hoc)

**Post hoc:** added at my request after F7–F9 were seen. Written and committed before F10 was run.

**Source.** Statistics Canada Table 18-10-0005-01, Consumer Price Index, annual average, Canada, all-items
(2002 = 100), archived with its SHA-256. Calendar-year averages, to match calendar-year disclosed pay.

**Specification.** F7(b) exactly as before, except that my pay in year (2014 + k) is carried forward to their
year by the CPI ratio (theirs ÷ mine) instead of by the scale increases. Everything else is unchanged:
cohort, k range, treatment of undisclosed years, minimum cell and pooling.

**Reported:**
- F7(b)'s table and verdict under the CPI adjustment, beside the original;
- cumulative scale increases against cumulative CPI growth, 2014–2025 and 2017–2025.

**Decision rule:** the F7(b) verdict is "robust to inflation" if it is the same under both adjustments. F7(b)'s
original result stands either way, and both are reported.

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
- 2026-12-03: follow-up analyses F1–F5 added, committed before any of them was run.
- 2026-12-03, implementation notes for F1–F5, written after your reply and before any F analysis was run
  (none changes a decision rule):
  - **Inputs.** You confirmed that the two same-day comparators (promoted 1 July 2025).
    The other listed inputs are not available. So (b2) is reported as not run; (b3) uses the proposed
    mapping (the 2023–2024 review governs the 1 May 2025 and 2026 increases), with 1 May 2024 and 2025
    as a sensitivity.
  - **Leave terms from my own disclosures.** Comparing my disclosed pay with my Workday bases (model
    paid(y) = B(y−1)/3 + 2B(y)/3 + stipend; it reproduces 2020 and 2021 to within $1) implies the
    sabbatical ran September 2024 to August 2025 at 85%, and gives the pay fraction for May–July 2022.
    F pay-lost figures use these implied terms. Analysis 3's published ranges are not changed.
  - **Thresholds.** T1/T2 by rank and year (FT page) replace analysis 3's stop at the lowest T1, because
    the counterfactuals can pass it. Feathering follows 13.3.3(c): the part of the increase up to the
    threshold at the full rating, the rest at the adjusted rating.
  - **OPA upper bound corrected to the MoA.** 13.3.3(e) excludes anyone who received an award in either of
    the previous two years. The upper variant is therefore one award in an eligible year, then none in
    the next two salary years. The expected variant (0.43 SIU per eligible year) is unchanged.
  - **Pay lost.** As in analysis 3, the 2025 difference is carried forward with scale only. Sensitivity:
    the 1 May 2026 increase is also replayed using the counterfactual rating that governs it.
  - **Comparator bases.** The same disclosure model, plus the 2022–23 reopener: the 2023 base includes
    the factor (1.03 × 1.02)/(1.01 × 1.01), and 2023 pay includes a retroactive payment of
    (1.03/1.01 − 1) × B(2022). A disclosed year whose pay is below the previous year's is treated as
    missing under rule 2 (leave or partial pay), and the chain restarts. v_t is the same as in my replay.
  - **F3** uses every inferred year, including the low-confidence ones. Sensitivity: clean years only.
  - **Decomposition.** A fifth term, "years without a clean inference", makes the terms sum to the gap.
    If a comparator has no clean year in common with me, the decomposition is reported as not possible.
  - **Hire years** come from the public collection (both same-day comparators were appointed in
    2012–2013; one cohort comparator in September 2016). An administrative role whose years are unknown
    cannot be excluded by year, so any flagged residual in that path is noted as possibly a stipend. A
    research chair is kept, because no source says a stipend is paid as salary.
- 2026-12-03, after F1–F5 were run:
  - Disclosure (no change to any result): the implementation-note commit was amended before it was pushed,
    only to remove a cohort comparator's name. Its author time is the time it was written, before the run.
  - Stated now, coded before the first run: in F3's average, a year in which only one same-day
    comparator's path can be inferred uses that path. This is why the average can exceed either path alone.
  - Privacy: the public report and macros give the same-day comparators only the comparisons above (gap,
    decomposition, reliable-year rating level, "rated like" results, total awards across both). Each
    comparator's per-year rows, leave-like breaks, flags and roles stay in `data/private/`.
- 2026-12-03, **post hoc** (added after results were seen, at the subject's request): follow-up F6,
  "Faculty of Health colleagues and the same-day comparators in the residual graphs". Descriptive only;
  no decision rule is added or changed, and no earlier result changes.
  - **What.** In the two main fits (S1_main, S2_main) and the half-year variants (S1_hy_main_drop/_ann,
    S2_hy_main_drop/_ann): where Comparators A and B fall (actual, leave-one-out fitted, residual,
    actual/fitted, position), and where the Faculty of Health colleagues fall as a group (count, median
    residual, median actual/fitted, median percentile). Under (a) "drop", the two are out of the fit and
    are predicted like me, against their annualized July–December rate.
  - **Reconciliation.** Each comparator-minus-me difference in actual pay is split exactly into: covariates
    (coefficient × difference in the model-matrix row, from the fit without me, grouped by covariate:
    years since hire and its square, lag, rank, rank at hire, highest degree, academic group); the
    leave-one-out part (their leave-one-out prediction minus their in-sample prediction); and the
    difference in residuals. No cause is assigned to any part.
  - **Graphs.** `fig:resid` marks the two by surname and adds the new promotion-group figure
    `fig:resid2`. Their two points come from `analysis_output/anomaly_residuals_named_<spec>.csv`, which
    holds no other colleague's data. The public residual files gain a Faculty of Health flag only where
    at least 5 Health colleagues other than the two named ones are in the fit (S1_main: all 50 are
    Health; S2_main: 4, two of them named, so the flag is withheld there to avoid identifying the other
    two). The fully labelled graphs, with SPHS (Stage 1) and Faculty of Health (Stage 2) highlighted,
    stay in `data/private/residual_graphs_labelled.pdf`.
- 2026-12-03, privacy (no change to any analysis or result): at my request, public outputs no longer name
  the two same-day comparators. They appear as Comparator A and Comparator B, and the names were removed
  from earlier entries of this file. `make anomaly-named` builds a named copy of the report in `data/private/`,
  and the name audit now covers both surnames. Earlier commits in the repository's history still contain the names.
- 2026-12-03: analyses F7–F8 (compression; position within the Professor rank) added at my request, committed before either was run.
- 2026-12-03, post hoc: F9 (gap at hire versus growth since) added at my request after F7 was seen; committed before F9 was run.
- 2026-12-03, post hoc, after F9's first result was seen. F9 found "narrowing after hire": my real growth was
  3.94% a year against a median of 3.10%. Selective increases are a dollar amount per rating point
  (13.3.3(b)), so at equal ratings the lower salary grows faster in percentage terms while the dollar gap
  stays the same. F9's percentage rule is kept and its result reported as found. Added, and labelled post hoc
  in the report: the same comparison in dollars. For each colleague, the median annual real-dollar increase
  from k = 3 to k_last (scale removed, in 2025 dollars), theirs against mine over the matching span.
  Decision rule: "gap set at hire" if the median difference is within ±0.1 of a 2025 selective increase unit
  ($470) a year; "widening" if above; "narrowing" if below.
- 2026-12-03, post hoc: F10 (CPI check on F7(b)) added at my request after F7–F9 were seen; committed before F10 was run.
