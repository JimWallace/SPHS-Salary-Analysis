#!/usr/bin/env Rscript
# anomaly_models.R
#
# The regression screen from the University's 2020-21 Salary Anomaly Working Group, without its
# rating-based terms (average R score, OPAs), applied to public salary data. Base R only.
#
#   Rscript scripts/anomaly_models.R                  # default
#   Rscript scripts/anomaly_models.R --with-ratings   # also compares the Stage 3 break-even with the
#                                                     # subject's own ratings (OFF by default; reads
#                                                     # data/private/subject_ratings.csv; writes only to
#                                                     # data/private/)
#
# Every model is fitted WITHOUT the subject's row and the subject's salary is predicted from that fit.
# Leave-one-out residuals for everyone else use the exact OLS identity e_i / (1 - h_ii) on the fit
# without the subject.
#
# Input:  data/private/anomaly_inputs.csv (scripts/anomaly_build_inputs.py)
# Outputs (no names; colleague-level values appear only as unlabelled, sorted residuals):
#   analysis_output/anomaly_fit_summary.csv       spec, stage, n, parameters, adj. R^2, residual SD
#   analysis_output/anomaly_coefficients.csv      spec, term, estimate, SE, t, p
#   analysis_output/anomaly_subject_results.csv   subject's fitted/actual/gap/ratio/flag/percentile/break-even
#   analysis_output/anomaly_subject_design.csv    subject's model-matrix row per spec (for the hand check)
#   analysis_output/anomaly_residuals_<spec>.csv  sorted LOO residuals (unlabelled; subject marked; Faculty of
#                                                 Health flag where at least 5 unnamed Health colleagues)
#   analysis_output/anomaly_residuals_named_<spec>.csv  the two same-day comparators' points only (F6, post hoc)
#   analysis_output/anomaly_results.tex           LaTeX macros for the report
#   analysis_output/anomaly_screen_rates.csv      the screen applied to every colleague: totals only
#   analysis_output/anomaly_table_{rank,screen,cs}.tex  tables for the added sections
# Private (data/private/, person ids): anomaly_model_samples.csv, anomaly_screen_rows.csv; F6 (post hoc):
#   followup_resid_labelled_{S1,S2}.csv, followup_reconciliation.csv, followup_health_summary.csv
#
# Specification sets: "core" (Table 1), "rank" (Stage 1 plus time in current rank), "cs" (Stage 2 fits with
# the subject's academic group set to Mathematics, the group that holds Computer Science).
options(stringsAsFactors = FALSE, warn = 1)

args <- commandArgs(trailingOnly = FALSE)
file_arg <- grep("--file=", args, value = TRUE)
root <- if (length(file_arg)) normalizePath(file.path(dirname(sub("--file=", "", file_arg[1])), "..")) else getwd()
with_ratings <- "--with-ratings" %in% commandArgs(trailingOnly = TRUE)
out_dir <- file.path(root, "analysis_output")

# Working Group constants (Appendix, Table 4 and "Identification of Individual Anomalies").
WG_R_COEF <- 27711.54
FLAG_ABS <- 5000
FLAG_REL <- 0.90
REF_YEAR <- 2025
INTERACTION_MIN_CELL <- 5   # Lag x rank-at-hire kept only if every non-reference hire rank has >= 5 people

d <- read.csv(file.path(root, "data", "private", "anomaly_inputs.csv"), check.names = FALSE)
num <- c("hire_year", "degree_year", "lag", "years_since_hire", "salary_2024", "salary_2025",
         "salary_max_2024_2025", "admin_flag", "admin_flag_confirmed", "leave_flag",
         "years_in_rank", "rank_start_censored", "promoted_2024_25", "mhi", "mhi_full")
for (v in num) d[[v]] <- suppressWarnings(as.numeric(d[[v]]))
blank <- function(x) is.na(x) | x == ""
d$hire_collected <- startsWith(d$hire_year_source, "collected")
d <- d[blank(d$exclude_reason), ]
stopifnot(sum(d$is_subject == 1) == 1)

# ---------------------------------------------------------------------------------------------------
# Specification builders
# ---------------------------------------------------------------------------------------------------

prep <- function(df, salary_var, rank_var = "current_rank", ref_year = REF_YEAR, impute = FALSE) {
  df$salary <- df[[salary_var]]
  df$rank <- df[[rank_var]]
  df$yrs <- ref_year - df$hire_year
  df$lag_missing <- 0
  if (impute) {
    # Robustness only: missing lag -> median lag of the same rank at hire (overall median if none),
    # with an indicator; missing rank at hire -> its own level.
    df$rank_at_hire[blank(df$rank_at_hire)] <- "Unknown"
    miss <- is.na(df$lag)
    df$lag_missing <- as.numeric(miss)
    for (i in which(miss)) {
      pool <- df$lag[!miss & df$rank_at_hire == df$rank_at_hire[i]]
      df$lag[i] <- if (length(pool)) median(pool) else median(df$lag[!miss])
    }
  }
  df
}

complete_rows <- function(df, vars) {
  ok <- rep(TRUE, nrow(df))
  for (v in vars) ok <- ok & !(is.na(df[[v]]) | df[[v]] == "")
  df[ok, ]
}

set_levels <- function(df) {
  lev <- function(x, ref) {
    present <- unique(x)
    ref <- if (ref %in% present) ref else names(sort(table(x), decreasing = TRUE))[1]
    factor(x, levels = c(ref, setdiff(sort(present), ref)))
  }
  if ("highest_degree" %in% names(df)) df$highest_degree <- lev(df$highest_degree, "Bachelor")
  if ("rank" %in% names(df)) df$rank <- lev(df$rank, "Assistant")
  if ("rank_at_hire" %in% names(df)) df$rank_at_hire <- lev(df$rank_at_hire, "Assistant")
  if ("group" %in% names(df)) df$group <- lev(df$group, "Health")
  df
}

# ---------------------------------------------------------------------------------------------------
# Fit, predict and report one specification
# ---------------------------------------------------------------------------------------------------

fit_spec <- function(spec, stage, label, df, formula_fn, notes = "", set = "core") {
  input <- df
  df <- set_levels(df)
  others <- df[df$is_subject != 1, ]
  subj <- df[df$is_subject == 1, ]
  stopifnot(nrow(subj) == 1)
  others <- droplevels(others)
  # Factor levels with a single observation cannot be estimated reliably; they stay in, and
  # aliasing is reported, but the subject's levels must exist in the fit.
  for (f in intersect(c("highest_degree", "rank", "rank_at_hire", "group"), names(df))) {
    if (!(as.character(subj[[f]]) %in% levels(others[[f]]))) stop(spec, ": subject's ", f, " not in fit")
    subj[[f]] <- factor(as.character(subj[[f]]), levels = levels(others[[f]]))
  }
  fs <- formula_fn(others)
  m <- lm(fs$formula, data = others)
  aliased <- names(coef(m))[is.na(coef(m))]
  fitted <- unname(predict(m, newdata = subj))
  actual <- subj$salary
  gap <- fitted - actual
  h <- hatvalues(m)
  loo_res <- residuals(m) / (1 - h)          # actual - LOO fitted, for each colleague
  subj_res <- actual - fitted                # the subject is out of sample already
  pct <- 100 * mean(loo_res < subj_res)      # share of colleagues with a lower (more negative) residual
  s <- summary(m)
  co <- as.data.frame(coef(s))
  co$term <- rownames(co)
  names(co)[1:4] <- c("estimate", "se", "t", "p")

  X <- model.matrix(delete.response(terms(m)), model.frame(delete.response(terms(m)), subj, xlev = m$xlevels))
  design <- data.frame(spec = spec, term = colnames(X), x = as.numeric(X[1, ]),
                       coef = unname(coef(m)[colnames(X)]))

  list(
    summary = data.frame(spec = spec, stage = stage, set = set, label = label, n = nrow(others),
                         parameters = length(coef(m)) - length(aliased), adj_r2 = s$adj.r.squared,
                         r2 = s$r.squared, resid_sd = s$sigma, interaction = fs$interaction,
                         aliased = paste(aliased, collapse = ";"), notes = notes),
    coefs = cbind(spec = spec, co[, c("term", "estimate", "se", "t", "p")]),
    subject = data.frame(spec = spec, stage = stage, set = set, label = label, n = nrow(others), fitted = fitted,
                         actual = actual, gap = gap, ratio = actual / fitted,
                         crit_abs = gap > FLAG_ABS, crit_rel = actual < FLAG_REL * fitted,
                         flagged = (gap > FLAG_ABS) & (actual < FLAG_REL * fitted),
                         loo_percentile = pct, breakeven_r = gap / WG_R_COEF),
    residuals = data.frame(spec = spec, residual = c(sort(unname(loo_res), na.last = TRUE), subj_res),
                           subject = c(rep(0, length(loo_res)), 1)),
    design = design,
    model = m,
    others = others,
    subj_df = subj,
    input = input,
    # Each colleague's leave-one-out prediction from the fit without the subject (private).
    loo = data.frame(spec = spec, person_id = others$person_id, unit = others$unit, actual = others$salary,
                     h = unname(h), loo_fitted = others$salary - unname(loo_res))
  )
}

# The subject's prediction from an existing fit with one input changed (e.g. academic group).
counterfactual <- function(r, spec, label, field, value, set, notes = "") {
  m <- r$model
  subj <- r$subj_df
  if (is.factor(r$others[[field]])) {
    if (!(value %in% levels(r$others[[field]]))) stop(spec, ": level ", value, " not in fit")
    subj[[field]] <- factor(value, levels = levels(r$others[[field]]))
  } else {
    subj[[field]] <- value
  }
  fitted <- unname(predict(m, newdata = subj))
  actual <- subj$salary
  gap <- fitted - actual
  loo_res <- r$loo$actual - r$loo$loo_fitted
  X <- model.matrix(delete.response(terms(m)), model.frame(delete.response(terms(m)), subj, xlev = m$xlevels))
  sm <- r$summary
  sm$spec <- spec; sm$set <- set; sm$label <- label; sm$notes <- notes
  list(
    summary = sm,
    coefs = NULL,
    subject = data.frame(spec = spec, stage = sm$stage, set = set, label = label, n = sm$n, fitted = fitted,
                         actual = actual, gap = gap, ratio = actual / fitted,
                         crit_abs = gap > FLAG_ABS, crit_rel = actual < FLAG_REL * fitted,
                         flagged = (gap > FLAG_ABS) & (actual < FLAG_REL * fitted),
                         loo_percentile = 100 * mean(loo_res < actual - fitted), breakeven_r = gap / WG_R_COEF),
    residuals = NULL,
    design = data.frame(spec = spec, term = colnames(X), x = as.numeric(X[1, ]), coef = unname(coef(m)[colnames(X)])),
    model = m, others = r$others, subj_df = subj, loo = NULL
  )
}

# A formula builder with extra terms; a term with no variation in the fit is left out.
with_terms <- function(base_fn, extra) function(others) {
  fs <- base_fn(others)
  keep <- extra[vapply(extra, function(t) length(unique(others[[t]])) > 1, TRUE)]
  if (length(keep)) fs$formula <- update(fs$formula, as.formula(paste(". ~ . +", paste(keep, collapse = " + "))))
  fs
}

# Model A (Stage 1): Working Group specification minus R score, OPAs, and the academic-group terms.
model_a <- function(others) {
  tab <- table(others$rank_at_hire)
  non_ref <- setdiff(names(tab), levels(others$rank_at_hire)[1])
  keep_int <- length(non_ref) > 0 && all(tab[non_ref] >= INTERACTION_MIN_CELL)
  rhs <- "lag + yrs + I(yrs^2)"
  for (f in c("highest_degree", "rank", "rank_at_hire")) if (nlevels(others[[f]]) > 1) rhs <- paste(rhs, "+", f)
  if ("lag_missing" %in% names(others) && any(others$lag_missing == 1)) rhs <- paste(rhs, "+ lag_missing")
  if (keep_int) rhs <- paste(rhs, "+ lag:rank_at_hire")
  list(formula = as.formula(paste("salary ~", rhs)), interaction = keep_int)
}

# Stage 2: seniority and lag, plus academic group (collapsed to Faculties).
model_s2 <- function(others) {
  rhs <- "yrs + I(yrs^2) + lag"
  if (nlevels(others$group) > 1) rhs <- paste(rhs, "+ group")
  if ("cohort2025" %in% names(others)) rhs <- paste(rhs, "+ cohort2025")
  if ("lag_missing" %in% names(others) && any(others$lag_missing == 1)) rhs <- paste(rhs, "+ lag_missing")
  list(formula = as.formula(paste("salary ~", rhs)), interaction = NA)
}

# ---------------------------------------------------------------------------------------------------
# Stage 1: Faculty of Health
# ---------------------------------------------------------------------------------------------------

h_all <- d[d$in_health == 1, ]
s1_vars <- c("salary", "rank", "rank_at_hire", "highest_degree", "lag", "yrs")
s1_base <- function(salary_var = "salary_2025", rank_var = "current_rank", ref_year = REF_YEAR,
                    fallback = FALSE, impute = FALSE) {
  df <- h_all
  if (!fallback) df <- df[df$hire_collected, ]
  df <- prep(df, salary_var, rank_var, ref_year, impute)
  complete_rows(df, s1_vars)
}

res <- list()
skipped <- data.frame(spec = character(), reason = character())
add <- function(expr) {
  # A specification that cannot predict the subject (e.g. every other member of the subject's group
  # removed) is recorded as not estimable instead of stopping the run.
  r <- tryCatch(expr, error = function(e) e)
  if (inherits(r, "error")) {
    msg <- conditionMessage(r)
    skipped[nrow(skipped) + 1, ] <<- list(sub(":.*", "", msg), msg)
  } else {
    res[[length(res) + 1]] <<- r
  }
}

base <- s1_base()
add(fit_spec("S1_main", 1, "Main: 2025 salaries", base, model_a))
s24 <- s1_base("salary_2024", "rank_2024", 2024)
s24$salary[s24$is_subject == 1] <- s24$salary_2024[s24$is_subject == 1]
add(fit_spec("S1_i_2024", 1, "(i) 2024 salaries, 2024 ranks", s24, model_a,
             "Subject's 2024 paid salary (no leave in 2024)."))
add(fit_spec("S1_ii_max", 1, "(ii) max(2024, 2025) for colleagues", s1_base("salary_max_2024_2025"), model_a))
add(fit_spec("S1_iii_admin", 1, "(iii) excluding confirmed administrative roles",
             base[base$admin_flag_confirmed != 1 | base$is_subject == 1, ], model_a))
add(fit_spec("S1_iii_admin_broad", 1, "(iii-b) excluding any administrative role",
             base[base$admin_flag != 1 | base$is_subject == 1, ], model_a))
add(fit_spec("S1_iv_leave", 1, "(iv) excluding likely leave", base[base$leave_flag != 1 | base$is_subject == 1, ], model_a))
add(fit_spec("S1_v_prof", 1, "(v) professorial ranks only", base[base$rank != "Lecturer", ], model_a))
# (vi) high leverage: hat > 2p/n or Cook's distance > 4/n in the main fit, removed and refitted.
by_spec <- function(spec) res[[which(vapply(res, function(r) r$summary$spec, "") == spec)]]
influential <- function(r) {
  m <- r$model
  r$others$person_id[hatvalues(m) > 2 * length(coef(m)) / nobs(m) | cooks.distance(m) > 4 / nobs(m)]
}
drop_ids <- influential(by_spec("S1_main"))
add(fit_spec("S1_vi_leverage", 1, "(vi) excluding high-leverage observations",
             base[!(base$person_id %in% drop_ids), ], model_a,
             sprintf("%d observations removed (hat > 2p/n or Cook's D > 4/n).", length(drop_ids))))
add(fit_spec("S1_vii_fallback", 1, "(vii) adding first-disclosure hire years", s1_base(fallback = TRUE), model_a,
             "Hire year = first disclosure year where no public source was found."))
add(fit_spec("S1_viii_impute", 1, "(viii) imputing missing lag and rank at hire",
             complete_rows(prep(h_all[h_all$hire_collected, ], "salary_2025", impute = TRUE), s1_vars), model_a,
             "Missing lag: median of the same rank at hire, with an indicator; missing rank at hire: own level."))

# Time in current rank (set "rank"). Promotion years come from changes in disclosed title across the
# 2011-2025 lists (anomaly_build_inputs.rank_timing). Where the promotion predates the first list at the
# current rank and the person was not hired at that rank, years in rank is a lower bound and
# rank_start_censored = 1.
rk <- base[!is.na(base$years_in_rank), ]
add(fit_spec("S1_x_rank_years", 1, "Adding years in current rank", rk,
             with_terms(model_a, c("years_in_rank", "rank_start_censored")),
             "Censored promotion years enter at their bound, with an indicator.", set = "rank"))
add(fit_spec("S1_x_rank_known", 1, "Years in rank, uncensored promotion years only",
             rk[rk$rank_start_censored != 1 | rk$is_subject == 1, ], with_terms(model_a, "years_in_rank"),
             set = "rank"))
add(fit_spec("S1_x_recent", 1, "Adding promoted in 2024 or 2025", rk, with_terms(model_a, "promoted_2024_25"),
             set = "rank"))

# ---------------------------------------------------------------------------------------------------
# Stage 2: the 2025 promotion pool, adjusted for seniority
# ---------------------------------------------------------------------------------------------------

p_all <- d[d$in_pool == 1, ]
p_all$group <- p_all$academic_group_s2
s2_vars <- c("salary", "lag", "yrs", "group")
s2_base <- function(salary_var = "salary_2025", ref_year = REF_YEAR, fallback = FALSE, impute = FALSE) {
  df <- p_all
  if (!fallback) df <- df[df$hire_collected, ]
  df <- prep(df, salary_var, "current_rank", ref_year, impute)
  df <- complete_rows(df, s2_vars)
  # Groups with fewer than 3 people (subject excluded) are pooled into "Other" and documented.
  tab <- table(df$group[df$is_subject != 1])
  small <- names(tab)[tab < 3 & names(tab) != "Health"]
  df$group[df$group %in% small] <- "Other"
  attr(df, "pooled") <- small
  df
}
pb <- s2_base()
pool_note <- function(df) if (length(attr(df, "pooled"))) paste("Pooled into Other:", paste(attr(df, "pooled"), collapse = ", ")) else ""
add(fit_spec("S2_main", 2, "Main: 2025 salaries", pb, model_s2, pool_note(pb)))
p24 <- s2_base("salary_2024", 2024)
p24$cohort2025 <- as.numeric(p24$pool_year == "2025")
add(fit_spec("S2_i_2024", 2, "(i) 2024 salaries, with promotion-year indicator", p24, model_s2, pool_note(p24)))
pmx <- s2_base("salary_max_2024_2025")
add(fit_spec("S2_ii_max", 2, "(ii) max(2024, 2025) for colleagues", pmx, model_s2, pool_note(pmx)))
add(fit_spec("S2_iii_admin", 2, "(iii) excluding confirmed administrative roles",
             pb[pb$admin_flag_confirmed != 1 | pb$is_subject == 1, ], model_s2))
add(fit_spec("S2_iv_leave", 2, "(iv) excluding likely leave", pb[pb$leave_flag != 1 | pb$is_subject == 1, ], model_s2))
drop2 <- influential(by_spec("S2_main"))
add(fit_spec("S2_vi_leverage", 2, "(vi) excluding high-leverage observations",
             pb[!(pb$person_id %in% drop2), ], model_s2,
             sprintf("%d observations removed (hat > 2p/n or Cook's D > 4/n).", length(drop2))))
pfb <- s2_base(fallback = TRUE)
add(fit_spec("S2_vii_fallback", 2, "(vii) adding first-disclosure hire years", pfb, model_s2, pool_note(pfb)))
pim <- s2_base(impute = TRUE)
add(fit_spec("S2_viii_impute", 2, "(viii) imputing missing lag", pim, model_s2, pool_note(pim)))

# Half-year promotion pay (set "halfyear"; docs/rebuttal_prereg.md, analysis 4). Colleagues whose
# disclosed rank changed between the 2024 and 2025 lists were promoted on 1 July 2025, so their 2025 pay
# is about half a year at the earlier rank. (a) drop them; (b) annualize: A = 2024 paid x 1.036 (May 2025
# scale) for Jan-Jun, and the Jul-Dec rate B = 2 x 2025 paid - A replaces the 2025 salary.
SCALE_MAY_2025 <- 0.036
promo25 <- function(df) df$is_subject != 1 & df$promotion_year %in% "2025" & df$promotion_year_source %in% "exact"
hy_drop <- function(df) {
  df <- df[!promo25(df), ]
  # Stage 2 rule re-applied to the reduced sample: groups with fewer than 3 people are pooled into Other.
  if ("group" %in% names(df)) {
    tab <- table(df$group[df$is_subject != 1])
    df$group[df$group %in% names(tab)[tab < 3 & names(tab) != "Health"]] <- "Other"
  }
  df
}
hy_ann <- function(df) {
  i <- promo25(df) & !is.na(df$salary_2024)
  df$salary[i] <- 2 * df$salary_2025[i] - df$salary_2024[i] * (1 + SCALE_MAY_2025)
  attr(df, "hy_counts") <- c(promoted = sum(promo25(df)), annualized = sum(i))
  df
}
hy_counts <- list()
for (h in list(list("S1_hy_main", 1, base, model_a), list("S1_hy_recent", 1, rk, with_terms(model_a, "promoted_2024_25")),
               list("S2_hy_main", 2, pb, model_s2))) {
  df <- h[[3]]
  hy_counts[[h[[1]]]] <- c(promoted = sum(promo25(df)), annualized = sum(promo25(df) & !is.na(df$salary_2024)))
  add(fit_spec(paste0(h[[1]], "_drop"), h[[2]], "(a) dropping 2025 promotees", hy_drop(df), h[[4]], set = "halfyear"))
  add(fit_spec(paste0(h[[1]], "_ann"), h[[2]], "(b) annualizing 2025 promotees", hy_ann(df), h[[4]], set = "halfyear"))
}

# Computer Science comparison, quick version (set "cs"): each Stage 2 fit, with the subject's academic
# group set to Mathematics (which holds Computer Science in the collapsed groups) instead of Health.
for (r in res[vapply(res, function(z) z$summary$stage == 2 && z$summary$set == "core", TRUE)]) {
  add(counterfactual(r, sub("^S2_", "S2_cs_", r$summary$spec), r$summary$label, "group", "Math", "cs",
                     "Subject's group set to Mathematics."))
}

# ---------------------------------------------------------------------------------------------------
# Computer Science sample (set "csfit"): the Stage 1 model fitted to Cheriton School of Computer Science
# faculty (collected under the same protocol), with the subject's own record predicted from that fit.
# Same specifications as Stage 1. Runs only when the CS sample has been collected.
# ---------------------------------------------------------------------------------------------------
c_all <- d[d$in_cs == 1 | d$is_subject == 1, ]
c_base <- function(salary_var = "salary_2025", rank_var = "current_rank", ref_year = REF_YEAR,
                   fallback = FALSE, impute = FALSE) {
  df <- c_all
  if (!fallback) df <- df[df$hire_collected | df$is_subject == 1, ]
  df <- prep(df, salary_var, rank_var, ref_year, impute)
  complete_rows(df, s1_vars)
}
if (sum(c_all$in_cs == 1 & c_all$hire_collected) >= 20) {
  cb <- c_base()
  add(fit_spec("C1_main", 1, "Main: 2025 salaries", cb, model_a, set = "csfit"))
  c24 <- c_base("salary_2024", "rank_2024", 2024)
  c24$salary[c24$is_subject == 1] <- c24$salary_2024[c24$is_subject == 1]
  add(fit_spec("C1_i_2024", 1, "(i) 2024 salaries, 2024 ranks", c24, model_a, set = "csfit"))
  add(fit_spec("C1_ii_max", 1, "(ii) max(2024, 2025) for colleagues", c_base("salary_max_2024_2025"), model_a,
               set = "csfit"))
  add(fit_spec("C1_iii_admin", 1, "(iii) excluding confirmed administrative roles",
               cb[cb$admin_flag_confirmed != 1 | cb$is_subject == 1, ], model_a, set = "csfit"))
  add(fit_spec("C1_iv_leave", 1, "(iv) excluding likely leave", cb[cb$leave_flag != 1 | cb$is_subject == 1, ],
               model_a, set = "csfit"))
  add(fit_spec("C1_v_prof", 1, "(v) professorial ranks only", cb[cb$rank != "Lecturer", ], model_a, set = "csfit"))
  cdrop <- influential(by_spec("C1_main"))
  add(fit_spec("C1_vi_leverage", 1, "(vi) excluding high-leverage observations", cb[!(cb$person_id %in% cdrop), ],
               model_a, sprintf("%d observations removed (hat > 2p/n or Cook's D > 4/n).", length(cdrop)),
               set = "csfit"))
  add(fit_spec("C1_vii_fallback", 1, "(vii) adding first-disclosure hire years", c_base(fallback = TRUE), model_a,
               set = "csfit"))
  add(fit_spec("C1_viii_impute", 1, "(viii) imputing missing lag and rank at hire",
               complete_rows(prep(c_all[c_all$hire_collected | c_all$is_subject == 1, ], "salary_2025",
                                  impute = TRUE), s1_vars), model_a, set = "csfit"))
}

# ---------------------------------------------------------------------------------------------------
# MHI affiliation (set "mhi"): each Faculty of Health specification refitted with an indicator for
# affiliation with the Master of Health Informatics (the March report's focused list), as a group term.
# The subject is MHI-affiliated, so his prediction includes the term; the "as non-MHI" counterfactual
# predicts the same record with the indicator at 0. Main-fit variants: the full Health Informatics roster,
# and an SPHS indicator so the MHI term compares within the School. (The full Health Informatics roster adds one
# person, who has no rank at hire and enters only the imputation specification, where mhi_full is used.)
# ---------------------------------------------------------------------------------------------------
for (r in res[vapply(res, function(z) z$summary$stage == 1 && z$summary$set == "core", TRUE)]) {
  sp <- sub("^S1_", "S1_mhi_", r$summary$spec)
  add(fit_spec(sp, 1, r$summary$label, r$input, with_terms(model_a, "mhi"), set = "mhi"))
  if (any(vapply(res, function(z) z$summary$spec == sp, TRUE)))
    add(counterfactual(by_spec(sp), sub("^S1_mhi_", "S1_mhizero_", sp), r$summary$label, "mhi", 0, "mhi0",
                       "Subject's MHI indicator set to 0."))
}
m_in <- by_spec("S1_main")$input
m_in$sphs <- as.numeric(m_in$unit == "SPHS")
add(fit_spec("S1_mhix_sphs", 1, "Main, with an SPHS indicator", m_in, with_terms(model_a, c("mhi", "sphs")),
             set = "mhix"))

# ---------------------------------------------------------------------------------------------------
# Write outputs
# ---------------------------------------------------------------------------------------------------

bind <- function(k) do.call(rbind, lapply(res, `[[`, k))
fits <- bind("summary"); coefs <- bind("coefs"); subj_all <- bind("subject"); design <- bind("design")
subj <- subj_all[subj_all$set == "core", ]
write.csv(fits, file.path(out_dir, "anomaly_fit_summary.csv"), row.names = FALSE)
write.csv(skipped, file.path(out_dir, "anomaly_skipped_specs.csv"), row.names = FALSE)
# Sample membership per specification, for the independent re-derivation (private: person ids).
samples <- do.call(rbind, lapply(res[vapply(res, function(r) r$summary$set != "cs", TRUE)],
                                  function(r) data.frame(spec = r$summary$spec, person_id = r$others$person_id,
                                                             salary = r$others$salary, lag = r$others$lag,
                                                             yrs = r$others$yrs)))
write.csv(samples, file.path(root, "data", "private", "anomaly_model_samples.csv"), row.names = FALSE)
write.csv(coefs, file.path(out_dir, "anomaly_coefficients.csv"), row.names = FALSE)
write.csv(subj_all, file.path(out_dir, "anomaly_subject_results.csv"), row.names = FALSE)
write.csv(design, file.path(out_dir, "anomaly_subject_design.csv"), row.names = FALSE)
# Sorted residuals for the two main fits. Public: position, residual, subject and the Faculty of Health flag
# (follow-up F6), no other field. Private (F6): the same rows with unit and a label for the subject and the two
# same-day comparators only (data/private/followup_comparators.csv). Public named file: the two same-day
# comparators' points only, at the positions they hold in the public file.
same_day <- read.csv(file.path(root, "data", "private", "followup_comparators.csv"))
same_day <- same_day[same_day$group == "same_day", ]
same_day <- same_day[order(same_day$public_name), ]
same_day$key <- paste0(same_day$surname, "|", same_day$given)
sorted_resid <- function(r) {
  m <- r$model
  rr <- data.frame(residual = c(unname(residuals(m) / (1 - hatvalues(m))), r$subject$actual - r$subject$fitted),
                   subject = c(rep(0, nrow(r$others)), 1),
                   in_health = c(r$others$in_health, r$subj_df$in_health),
                   unit = c(r$others$unit, r$subj_df$unit),
                   key = c(r$others$name_key, r$subj_df$name_key))
  rr <- rr[order(rr$residual), ]
  rr$position <- seq_len(nrow(rr))
  rr$label <- ifelse(rr$subject == 1, "Wallace", same_day$public_name[match(rr$key, same_day$key)])
  rr$label[is.na(rr$label)] <- ""
  rr
}
# The public Faculty of Health flag is written only where at least HEALTH_MIN_CELL Health colleagues other than
# the two named comparators are in the fit; with fewer, the flag would point at a handful of identifiable people
# (e.g. the Health faculty promoted in 2024), so it stays in the private file only.
HEALTH_MIN_CELL <- 5
health_unnamed <- function(r) sum(r$others$in_health == 1 & !(r$others$name_key %in% same_day$key))
for (spec in c("S1_main", "S2_main")) {
  rr <- sorted_resid(by_spec(spec))
  rr$residual <- round(rr$residual)
  pub_cols <- c("position", "residual", "subject", if (health_unnamed(by_spec(spec)) >= HEALTH_MIN_CELL) "in_health")
  write.csv(rr[, pub_cols],
            file.path(out_dir, sprintf("anomaly_residuals_%s.csv", spec)), row.names = FALSE, quote = FALSE)
  rr$named <- match(rr$key, same_day$key, nomatch = 0)
  nm <- rr[rr$named > 0, c("position", "residual", "label", "named")]
  write.csv(nm, file.path(out_dir, sprintf("anomaly_residuals_named_%s.csv", spec)), row.names = FALSE, quote = FALSE)
  rr$sphs <- as.numeric(rr$unit == "SPHS")
  # Private file only: the real names (same_day$real_name); public files carry the pseudonyms.
  rr$label[rr$named > 0] <- same_day$real_name[rr$named[rr$named > 0]]
  write.csv(rr[, c("position", "residual", "subject", "in_health", "sphs", "named", "unit", "label")],
            file.path(root, "data", "private", sprintf("followup_resid_labelled_%s.csv", sub("_main", "", spec))),
            row.names = FALSE, quote = FALSE)
}

money <- function(x) {
  s <- formatC(abs(round(x)), format = "d", big.mark = ",")
  paste0(if (x < 0) "$-$" else "", "\\$", gsub(",", "{,}", s))
}
mac <- c("% Generated by scripts/anomaly_models.R. Do not edit.")
put <- function(name, value) mac <<- c(mac, sprintf("\\newcommand{\\%s}{%s}", name, value))
for (i in seq_len(nrow(subj_all))) {
  subj_i <- subj_all[i, ]
  key <- sub("^S1_", "One", sub("^S2_", "Two", subj_i$spec))
  key <- gsub("[^A-Za-z]", "", key)
  f <- fits[fits$spec == subj_i$spec, ]
  put(paste0(key, "N"), subj_i$n)
  put(paste0(key, "Fitted"), money(subj_i$fitted))
  put(paste0(key, "Actual"), money(subj_i$actual))
  put(paste0(key, "Gap"), money(subj_i$gap))
  put(paste0(key, "Ratio"), sprintf("%.1f", 100 * subj_i$ratio))
  put(paste0(key, "Flag"), if (subj_i$flagged) "Yes" else "No")
  put(paste0(key, "CritAbs"), if (subj_i$crit_abs) "Yes" else "No")
  put(paste0(key, "CritRel"), if (subj_i$crit_rel) "Yes" else "No")
  put(paste0(key, "Pct"), sprintf("%.0f", subj_i$loo_percentile))
  put(paste0(key, "BreakEven"), sprintf("%.2f", subj_i$breakeven_r))
  put(paste0(key, "AdjRsq"), sprintf("%.0f", 100 * f$adj_r2))
  put(paste0(key, "ResidSD"), money(f$resid_sd))
}
for (sp in c("S1_main", "S2_main")) {
  k <- if (sp == "S1_main") "Onemain" else "Twomain"
  r <- subj[subj$spec == sp, ]
  # In residual terms (actual - fitted), the two-part rule is: residual < -max(5000, 0.1 * fitted).
  put(paste0(k, "ResidRaw"), sprintf("%.0f", r$actual - r$fitted))
  put(paste0(k, "FlagLineRaw"), sprintf("%.0f", -max(FLAG_ABS, (1 - FLAG_REL) * r$fitted)))
  put(paste0(k, "FlagLine"), money(max(FLAG_ABS, (1 - FLAG_REL) * r$fitted)))
  put(paste0(k, "Pos"), sum(res[[which(vapply(res, function(z) z$summary$spec, "") == sp)]]$residuals$residual <
                              (r$actual - r$fitted)) + 1)
  put(paste0(k, "Total"), r$n + 1)
}
put("WGRCoef", paste0("\\$", gsub(",", "{,}", formatC(WG_R_COEF, format = "f", digits = 2, big.mark = ","))))
put("NSpecs", nrow(subj)); put("NSpecsOne", sum(subj$stage == 1)); put("NSpecsTwo", sum(subj$stage == 2))
put("NFlagOne", sum(subj$flagged & subj$stage == 1)); put("NFlagTwo", sum(subj$flagged & subj$stage == 2))
rng <- function(x, f) sprintf(f, min(x), max(x))
put("BreakEvenRange", rng(subj$breakeven_r, "%.2f to %.2f"))
put("RatioRangeTwoUnflagged", if (any(!subj$flagged & subj$stage == 2))
  rng(100 * subj$ratio[!subj$flagged & subj$stage == 2], "%.1f to %.1f") else "--")
put("GapRangeOne", paste(money(min(subj$gap[subj$stage == 1])), "to", money(max(subj$gap[subj$stage == 1]))))
put("GapRangeTwo", paste(money(min(subj$gap[subj$stage == 2])), "to", money(max(subj$gap[subj$stage == 2]))))

# Table: subject's result in every specification.
yn <- function(x) ifelse(x, "Yes", "No")
lines <- c("% Generated by scripts/anomaly_models.R. Do not edit.")
for (st in 1:2) {
  lines <- c(lines, sprintf("\\multicolumn{8}{l}{\\textit{Stage %d: %s}} \\\\", st,
                            if (st == 1) "Faculty of Health" else "faculty promoted to Professor in 2024 or 2025"))
  sub <- subj[subj$stage == st, ]
  for (i in seq_len(nrow(sub))) {
    lines <- c(lines, sprintf("%s & %d & %s & %s & %s & %.1f\\%% & %s & %.2f \\\\",
      sub$label[i], sub$n[i], money(sub$fitted[i]), money(sub$actual[i]), money(sub$gap[i]),
      100 * sub$ratio[i], yn(sub$flagged[i]), sub$breakeven_r[i]))
  }
  if (st == 1) lines <- c(lines, "\\midrule")
}
writeLines(lines, file.path(out_dir, "anomaly_table_subject.tex"))

# Table: coefficients of the two main fits.
lab <- c("(Intercept)" = "Intercept", lag = "Lag (years, degree to hire)", yrs = "Years since hire",
         "I(yrs^2)" = "Years since hire, squared", rankAssociate = "Current rank: Associate",
         rankLecturer = "Current rank: Lecturer", rankProfessor = "Current rank: Professor",
         rank_at_hireAssociate = "Hired as Associate", rank_at_hireLecturer = "Hired as Lecturer",
         rank_at_hireProfessor = "Hired as Professor", groupArts = "Group: Arts", groupEng = "Group: Engineering",
         groupEnv = "Group: Environment", groupMath = "Group: Mathematics", groupSci = "Group: Science",
         groupOther = "Group: other (pooled)")
num0 <- function(x) gsub(",", "{,}", formatC(round(x), format = "d", big.mark = ","))
ct <- c("% Generated by scripts/anomaly_models.R. Do not edit.")
for (sp in c("S1_main", "S2_main")) {
  co <- coefs[coefs$spec == sp, ]
  f <- fits[fits$spec == sp, ]
  ct <- c(ct, sprintf("\\multicolumn{3}{l}{\\textit{%s}} \\\\",
                      if (sp == "S1_main") "Stage 1: Faculty of Health" else "Stage 2: promotion group"))
  for (i in seq_len(nrow(co))) {
    nm <- if (co$term[i] %in% names(lab)) lab[[co$term[i]]] else co$term[i]
    ct <- c(ct, sprintf("%s & %s & %s \\\\", nm, num0(co$estimate[i]), num0(co$se[i])))
  }
  ct <- c(ct, sprintf("\\multicolumn{3}{l}{$n = %d$; adjusted $R^2 = %.2f$; residual SD %s} \\\\",
                      f$n, f$adj_r2, money(f$resid_sd)))
  if (sp == "S1_main") ct <- c(ct, "\\midrule")
}
writeLines(ct, file.path(out_dir, "anomaly_table_coefficients.tex"))

# ---------------------------------------------------------------------------------------------------
# The screen applied to every colleague (Stage 1, core specifications). Each colleague's prediction is
# their leave-one-out prediction from the fit without the subject; the two-part rule is applied as for the
# subject. Rows with h_ii = 1 (the only member of a category) have no leave-one-out prediction and are
# counted as not estimable. Row-level results stay in data/private/; the public file has totals only.
# ---------------------------------------------------------------------------------------------------
UNITS <- c("SPHS", "KHS", "RLS")
scr_res <- res[vapply(res, function(r) r$summary$stage == 1 && r$summary$set == "core", TRUE)]
rows <- do.call(rbind, lapply(scr_res, function(r) {
  l <- r$loo
  l$estimable <- l$h < 1 - 1e-8 & is.finite(l$loo_fitted)
  l$ratio <- ifelse(l$estimable, l$actual / l$loo_fitted, NA)
  l$flagged <- l$estimable & (l$loo_fitted - l$actual > FLAG_ABS) & (l$actual < FLAG_REL * l$loo_fitted)
  l
}))
write.csv(rows[, c("spec", "person_id", "unit", "actual", "loo_fitted", "ratio", "flagged", "estimable")],
          file.path(root, "data", "private", "anomaly_screen_rows.csv"), row.names = FALSE)
q <- function(x, p) unname(quantile(x, p, na.rm = TRUE, type = 7))
rates <- do.call(rbind, lapply(scr_res, function(r) {
  l <- rows[rows$spec == r$summary$spec, ]
  e <- l[l$estimable, ]
  out <- data.frame(spec = r$summary$spec, label = r$summary$label, n = nrow(l), n_estimable = nrow(e),
                    n_flagged = sum(e$flagged), pct_flagged = round(100 * mean(e$flagged), 1),
                    ratio_p10 = round(q(e$ratio, 0.10), 3), ratio_p25 = round(q(e$ratio, 0.25), 3),
                    ratio_median = round(q(e$ratio, 0.50), 3), ratio_p75 = round(q(e$ratio, 0.75), 3),
                    ratio_p90 = round(q(e$ratio, 0.90), 3),
                    subject_flagged = subj$flagged[subj$spec == r$summary$spec])
  for (u in UNITS) {
    out[[paste0("n_", u)]] <- sum(e$unit == u)
    out[[paste0("flagged_", u)]] <- sum(e$flagged & e$unit == u)
  }
  out
}))
write.csv(rates, file.path(out_dir, "anomaly_screen_rates.csv"), row.names = FALSE)

pct1 <- function(x) sprintf("%.1f", 100 * x)
st <- c("% Generated by scripts/anomaly_models.R. Do not edit.")
for (i in seq_len(nrow(rates))) {
  z <- rates[i, ]
  st <- c(st, sprintf("%s & %d & %d & %d & %.0f\\%% & %s--%s & %s--%s & %s & %s & %s \\\\",
    z$label, z$n_estimable, z$n - z$n_estimable, z$n_flagged, z$pct_flagged,
    pct1(z$ratio_p25), pct1(z$ratio_p75), pct1(z$ratio_p10), pct1(z$ratio_p90),
    sprintf("%d/%d", z$flagged_SPHS, z$n_SPHS), sprintf("%d/%d", z$flagged_KHS, z$n_KHS),
    sprintf("%d/%d", z$flagged_RLS, z$n_RLS)))
}
writeLines(st, file.path(out_dir, "anomaly_table_screen.tex"))
m0 <- rates[rates$spec == "S1_main", ]
put("ScrN", m0$n_estimable); put("ScrNotEst", m0$n - m0$n_estimable); put("ScrFlag", m0$n_flagged)
put("ScrPct", sprintf("%.0f", m0$pct_flagged))
put("ScrMedian", pct1(m0$ratio_median)); put("ScrIQR", paste0(pct1(m0$ratio_p25), "\\% to ", pct1(m0$ratio_p75), "\\%"))
put("ScrDecile", paste0(pct1(m0$ratio_p10), "\\% to ", pct1(m0$ratio_p90), "\\%"))
for (u in UNITS) put(paste0("Scr", u), sprintf("%d of %d", m0[[paste0("flagged_", u)]], m0[[paste0("n_", u)]]))
put("ScrFlagRange", sprintf("%d to %d", min(rates$n_flagged), max(rates$n_flagged)))
put("ScrPctRange", sprintf("%.0f\\%% to %.0f\\%%", min(rates$pct_flagged), max(rates$pct_flagged)))
put("ScrSpecs", nrow(rates))

# Tables for time in rank and the Computer Science comparison, in the format of Table 1.
row_tex <- function(z, label = z$label) sprintf("%s & %d & %s & %s & %s & %.1f\\%% & %s & %.2f \\\\",
  label, z$n, money(z$fitted), money(z$actual), money(z$gap), 100 * z$ratio, yn(z$flagged), z$breakeven_r)
yn <- function(x) ifelse(x, "Yes", "No")
rt <- c("% Generated by scripts/anomaly_models.R. Do not edit.",
        row_tex(subj_all[subj_all$spec == "S1_main", ], "Main (Table 1)"))
for (i in which(subj_all$set == "rank")) rt <- c(rt, row_tex(subj_all[i, ]))
writeLines(rt, file.path(out_dir, "anomaly_table_rank.tex"))
# Half-year promotion pay (pre-registered analysis 4): each base fit, then (a) and (b).
hy_base <- c(S1_hy_main = "S1_main", S1_hy_recent = "S1_x_recent", S2_hy_main = "S2_main")
hy_title <- c(S1_hy_main = "Faculty of Health, main", S1_hy_recent = "Faculty of Health, recent-promotion indicator",
              S2_hy_main = "Promotion group, main")
ht <- c("% Generated by scripts/anomaly_models.R. Do not edit.")
for (k in names(hy_base)) {
  ht <- c(ht, sprintf("\\multicolumn{8}{l}{\\textit{%s}} \\\\", hy_title[[k]]),
          row_tex(subj_all[subj_all$spec == hy_base[[k]], ], "As reported"))
  for (v in c("drop", "ann")) {
    z <- subj_all[subj_all$spec == paste0(k, "_", v), ]
    if (nrow(z)) ht <- c(ht, row_tex(z))
  }
  if (k != "S2_hy_main") ht <- c(ht, "\\midrule")
  key <- sub("^S1_", "One", sub("^S2_", "Two", k)); key <- gsub("[^A-Za-z]", "", key)
  put(paste0(key, "Promoted"), hy_counts[[k]][["promoted"]])
  put(paste0(key, "Annualized"), hy_counts[[k]][["annualized"]])
}
writeLines(ht, file.path(out_dir, "anomaly_table_halfyear.tex"))
hy <- subj_all[subj_all$set == "halfyear", ]
put("HYSpecs", nrow(hy)); put("HYFlagN", sum(hy$flagged))
put("HYRatioRange", rng(100 * hy$ratio, "%.1f to %.1f"))
cs <-subj_all[subj_all$set == "cs", ]
ctab <- c("% Generated by scripts/anomaly_models.R. Do not edit.")
for (i in seq_len(nrow(cs))) {
  h <- subj_all[subj_all$spec == sub("^S2_cs_", "S2_", cs$spec[i]), ]
  ctab <- c(ctab, sprintf("%s & %d & %s & %s & %s & %.1f\\%% & %s & %.2f \\\\", cs$label[i], cs$n[i],
    money(h$fitted), money(cs$fitted[i]), money(cs$gap[i]), 100 * cs$ratio[i], yn(cs$flagged[i]), cs$breakeven_r[i]))
}
writeLines(ctab, file.path(out_dir, "anomaly_table_cs.tex"))

coef_of <- function(sp, term) coefs[coefs$spec == sp & coefs$term == term, ]
for (x in list(c("RankYearsCoef", "S1_x_rank_years", "years_in_rank"),
               c("RankKnownCoef", "S1_x_rank_known", "years_in_rank"),
               c("RankCensCoef", "S1_x_rank_years", "rank_start_censored"),
               c("RecentCoef", "S1_x_recent", "promoted_2024_25"),
               c("MathCoef", "S2_main", "groupMath"))) {
  co <- coef_of(x[2], x[3])
  put(x[1], if (nrow(co)) money(co$estimate) else "--")
  put(paste0(x[1], "SE"), if (nrow(co)) money(co$se) else "--")
  put(paste0(x[1], "Abs"), if (nrow(co)) money(abs(co$estimate)) else "--")
}
rkd <- by_spec("S1_x_rank_years")$others
put("RankRecentN", sum(rkd$promoted_2024_25 == 1)); put("RankRecentTwentyFiveN", sum(rkd$promoted_2024_25 == 1 & as.numeric(rkd$promotion_year) == 2025))
put("RankCensN", sum(rkd$rank_start_censored == 1))
put("RankKnownDropped", by_spec("S1_x_rank_years")$summary$n - by_spec("S1_x_rank_known")$summary$n)
p2 <- by_spec("S2_main")$others
put("TwoMathN", sum(p2$group == "Math")); put("TwoMathCS", sum(p2$group == "Math" & p2$academic_group == "CSCS"))
put("TwoHealthN", sum(p2$group == "Health"))
put("CSFlagN", sum(cs$flagged)); put("CSSpecs", nrow(cs))
put("CSGapRange", paste(money(min(cs$gap)), "to", money(max(cs$gap))))
put("CSRatioRange", rng(100 * cs$ratio, "%.1f to %.1f"))
cf <- subj_all[subj_all$set == "csfit", ]
ft <- c("% Generated by scripts/anomaly_models.R. Do not edit.")
for (i in seq_len(nrow(cf))) ft <- c(ft, row_tex(cf[i, ]))
writeLines(ft, file.path(out_dir, "anomaly_table_csfit.tex"))
if (nrow(cf)) {
  put("NSpecsC", nrow(cf)); put("NFlagC", sum(cf$flagged))
  put("GapRangeC", paste(money(min(cf$gap)), "to", money(max(cf$gap))))
  put("RatioRangeC", rng(100 * cf$ratio, "%.1f to %.1f"))
  put("BreakEvenRangeC", rng(cf$breakeven_r, "%.2f to %.2f"))
  cm <- by_spec("C1_main")
  put("CmainProfPrem", { co <- coef_of("C1_main", "rankProfessor"); co2 <- coef_of("C1_main", "rankAssociate")
                         if (nrow(co) && nrow(co2)) money(co$estimate - co2$estimate) else "--" })
}
# MHI table: the group term and the subject's prediction, by specification.
mh <- subj_all[subj_all$set %in% c("mhi", "mhix"), ]
mt <- c("% Generated by scripts/anomaly_models.R. Do not edit.")
for (i in seq_len(nrow(mh))) {
  sp <- mh$spec[i]
  term <- "mhi"
  co <- coef_of(sp, term)
  o <- by_spec(sp)$others
  n_mhi <- sum(o[[term]] == 1)
  base_sp <- if (startsWith(sp, "S1_mhix")) "S1_main" else sub("^S1_mhi_", "S1_", sp)
  b0 <- subj_all[subj_all$spec == base_sp, ]
  mt <- c(mt, sprintf("%s & %d & %d & %s & %s & %s & %s & %.1f\\%% & %s \\\\",
    mh$label[i], mh$n[i], n_mhi, money(co$estimate), money(co$se), money(b0$fitted), money(mh$fitted[i]),
    100 * mh$ratio[i], yn(mh$flagged[i])))
  if (sp == "S1_mhi_viii_impute") mt <- c(mt, "\\midrule")
}
writeLines(mt, file.path(out_dir, "anomaly_table_mhi.tex"))
mco <- coefs[startsWith(coefs$spec, "S1_mhi_") & coefs$term == "mhi", ]
put("MHICoef", money(coef_of("S1_mhi_main", "mhi")$estimate)); put("MHICoefSE", money(coef_of("S1_mhi_main", "mhi")$se))
put("MHICoefAbs", money(abs(coef_of("S1_mhi_main", "mhi")$estimate)))
put("MHIP", sprintf("%.2f", coef_of("S1_mhi_main", "mhi")$p))
put("MHICoefRange", paste(money(min(mco$estimate)), "to", money(max(mco$estimate))))
put("MHISpecs", nrow(mco)); put("MHINeg", sum(mco$estimate < 0)); put("MHISig", sum(mco$p < 0.05))
put("MHIColleagues", sum(by_spec("S1_mhi_main")$others$mhi == 1))
put("MHISphsCoef", money(coef_of("S1_mhix_sphs", "mhi")$estimate))
put("MHISphsCoefSE", money(coef_of("S1_mhix_sphs", "mhi")$se))
put("SPHSCoef", money(coef_of("S1_mhix_sphs", "sphs")$estimate))
put("SPHSCoefSE", money(coef_of("S1_mhix_sphs", "sphs")$se))
m0 <- subj_all[subj_all$spec == "S1_mhizero_main", ]
put("MHIzeroFitted", money(m0$fitted)); put("MHIzeroRatio", sprintf("%.1f", 100 * m0$ratio))
mm <- subj_all[subj_all$set == "mhi", ]
put("MHIFlagN", sum(mm$flagged)); put("MHIRatioRange", rng(100 * mm$ratio, "%.1f to %.1f"))

# ---------------------------------------------------------------------------------------------------
# Follow-up F6 (post hoc: added after results were seen, at the subject's request; descriptive only, no
# decision rule; docs/rebuttal_prereg.md change log). Where the two same-day comparators and the Faculty of
# Health members fall in the two main fits and the half-year variants, and each comparator-minus-subject
# difference in actual pay split into: covariates (coefficient x difference, fit without the subject), the
# leave-one-out adjustment (comparator's LOO prediction minus in-sample prediction), and the residual.
# Under (a) "drop", the comparators are out of the fit and are predicted like the subject, against their
# annualized July-December rate. Person-level rows (the subject and the two comparators only) go to
# data/private/followup_reconciliation.csv; the public file gets macros only.
# ---------------------------------------------------------------------------------------------------
term_group <- function(t) {
  if (t %in% c("yrs", "I(yrs^2)")) "hire" else if (startsWith(t, "lag")) "lag"
  else if (startsWith(t, "rank_at_hire")) "rank_at_hire" else if (startsWith(t, "rank")) "rank"
  else if (startsWith(t, "highest_degree")) "degree" else if (startsWith(t, "group")) "group"
  else if (t == "(Intercept)") "intercept" else t
}
xrow <- function(m, row) {
  tt <- delete.response(terms(m))
  X <- model.matrix(tt, model.frame(tt, row, xlev = m$xlevels))
  b <- coef(m)[colnames(X)]
  b[is.na(b)] <- 0
  b * X[1, ]
}
F6_GROUPS <- c("hire", "lag", "rank", "rank_at_hire", "degree", "group")
f6 <- list(); f6_health <- list()
for (sp in c("S1_main", "S1_hy_main_drop", "S1_hy_main_ann", "S2_main", "S2_hy_main_drop", "S2_hy_main_ann")) {
  r <- by_spec(sp); m <- r$model; o <- r$others
  loo_res <- unname(residuals(m) / (1 - hatvalues(m)))
  s_res <- r$subject$actual - r$subject$fitted
  bs <- xrow(m, r$subj_df)
  s_in <- r$subj_df
  f6[[length(f6) + 1]] <- data.frame(spec = sp, label = "Wallace", in_sample = 0, yrs = s_in$yrs, lag = s_in$lag,
    years_since_degree = REF_YEAR - s_in$degree_year, years_in_rank = s_in$years_in_rank,
    actual = r$subject$actual, fitted_in = r$subject$fitted, loo_fitted = r$subject$fitted, residual = s_res,
    ratio = r$subject$ratio, position = sum(loo_res < s_res) + 1, total = length(loo_res) + 1,
    pct = 100 * mean(loo_res < s_res), d_actual = 0, d_hire = 0, d_lag = 0, d_rank = 0, d_rank_at_hire = 0,
    d_degree = 0, d_group = 0, d_loo_adj = 0, d_residual = 0)
  for (k in seq_len(nrow(same_day))) {
    i <- match(same_day$key[k], o$name_key)
    if (!is.na(i)) {
      row <- o[i, ]; actual <- o$salary[i]; fin <- unname(fitted(m)[i]); res_k <- loo_res[i]
      others_res <- loo_res[-i]
    } else {
      bo <- by_spec(if (startsWith(sp, "S1")) "S1_main" else "S2_main")$others
      row <- bo[match(same_day$key[k], bo$name_key), ]
      for (f in names(row)) if (is.factor(row[[f]])) row[[f]] <- as.character(row[[f]])
      actual <- 2 * row$salary_2025 - row$salary_2024 * (1 + SCALE_MAY_2025)
      fin <- unname(predict(m, newdata = row)); res_k <- actual - fin
      others_res <- loo_res
    }
    contrib <- xrow(m, row) - bs
    g <- tapply(contrib, vapply(names(contrib), term_group, ""), sum)
    gv <- function(x) if (x %in% names(g)) unname(g[[x]]) else 0
    stopifnot(abs(sum(g) - (fin - r$subject$fitted)) < 1e-6)
    f6[[length(f6) + 1]] <- data.frame(spec = sp, label = same_day$public_name[k], in_sample = as.numeric(!is.na(i)),
      yrs = row$yrs, lag = row$lag, years_since_degree = REF_YEAR - row$degree_year, years_in_rank = row$years_in_rank,
      actual = actual, fitted_in = fin, loo_fitted = actual - res_k, residual = res_k, ratio = actual / (actual - res_k),
      position = sum(c(others_res, s_res) < res_k) + 1, total = length(others_res) + 2,
      pct = 100 * mean(others_res < res_k), d_actual = actual - r$subject$actual,
      d_hire = gv("hire"), d_lag = gv("lag"), d_rank = gv("rank"), d_rank_at_hire = gv("rank_at_hire"),
      d_degree = gv("degree"), d_group = gv("group"), d_loo_adj = (actual - res_k) - fin, d_residual = res_k - s_res)
  }
  # Faculty of Health members other than the subject: their LOO residuals, ratios and percentiles among
  # all colleagues in the fit (each against the others).
  hh <- which(o$in_health == 1)
  pct_i <- vapply(hh, function(j) 100 * mean(loo_res[-j] < loo_res[j]), 0)
  f6_health[[length(f6_health) + 1]] <- data.frame(spec = sp, n = nrow(o), n_health = length(hh),
    median_resid = median(loo_res[hh]), median_ratio = median(o$salary[hh] / (o$salary[hh] - loo_res[hh])),
    median_pct = median(pct_i), n_below_subject = sum(loo_res[hh] < s_res))
}
f6 <- do.call(rbind, f6); f6_health <- do.call(rbind, f6_health)
f6$d_covariates <- with(f6, d_hire + d_lag + d_rank + d_rank_at_hire + d_degree + d_group)
stopifnot(all(abs(with(f6, d_covariates + d_loo_adj + d_residual - d_actual)) < 1e-6))
write.csv(f6, file.path(root, "data", "private", "followup_reconciliation.csv"), row.names = FALSE)
write.csv(f6_health, file.path(root, "data", "private", "followup_health_summary.csv"), row.names = FALSE)
f6key <- c(S1_main = "One", S2_main = "Two", S1_hy_main_drop = "OneDrop", S1_hy_main_ann = "OneAnn",
           S2_hy_main_drop = "TwoDrop", S2_hy_main_ann = "TwoAnn")
f6lab <- c(`Comparator A` = "CompA", `Comparator B` = "CompB")
for (i in seq_len(nrow(f6))) {
  z <- f6[i, ]
  if (z$label == "Wallace") next
  k <- paste0("Fs", f6lab[[z$label]], f6key[[z$spec]])
  put(paste0(k, "Ratio"), sprintf("%.1f", 100 * z$ratio))
  put(paste0(k, "Resid"), money(z$residual))
  put(paste0(k, "Pos"), z$position); put(paste0(k, "Total"), z$total)
  if (z$spec %in% c("S1_main", "S2_main")) {
    put(paste0(k, "DActual"), money(z$d_actual)); put(paste0(k, "DCov"), money(z$d_covariates))
    put(paste0(k, "DHire"), money(z$d_hire)); put(paste0(k, "DLag"), money(z$d_lag))
    put(paste0(k, "DLoo"), money(z$d_loo_adj)); put(paste0(k, "DResid"), money(z$d_residual))
    put(paste0(k, "DFitted"), money(z$d_covariates + z$d_loo_adj))
  }
}
for (i in seq_len(nrow(f6_health))) {
  z <- f6_health[i, ]
  k <- paste0("FsHealth", f6key[[z$spec]])
  put(paste0(k, "N"), z$n_health)
  # Summaries of the Health colleagues are public only above the same minimum cell as the flag.
  if (sum(by_spec(z$spec)$others$in_health == 1 & !(by_spec(z$spec)$others$name_key %in% same_day$key)) < HEALTH_MIN_CELL) next
  put(paste0(k, "MedResid"), money(z$median_resid))
  put(paste0(k, "MedRatio"), sprintf("%.1f", 100 * z$median_ratio)); put(paste0(k, "MedPct"), sprintf("%.0f", z$median_pct))
  put(paste0(k, "BelowMe"), z$n_below_subject)
}
writeLines(mac, file.path(out_dir, "anomaly_results.tex"))

if (nrow(skipped)) { cat("\n== Not estimable ==\n"); print(skipped) }
cat("\n== Fit summary ==\n"); print(fits[, c("spec", "n", "parameters", "adj_r2", "resid_sd", "interaction", "aliased")], digits = 3)
cat("\n== Subject ==\n"); print(subj_all[, c("spec", "n", "fitted", "actual", "gap", "ratio", "flagged", "loo_percentile", "breakeven_r")], digits = 4)

# ---------------------------------------------------------------------------------------------------
# Stage 3 comparison with the subject's own ratings: OFF unless --with-ratings.
# ---------------------------------------------------------------------------------------------------
if (with_ratings) {
  rf <- file.path(root, "data", "private", "subject_ratings.csv")   # columns: year, rating
  if (!file.exists(rf)) stop("--with-ratings needs ", rf)
  r <- read.csv(rf)
  r <- r[r$year >= 2014 & r$year <= 2020, ]
  out <- data.frame(spec = subj$spec, breakeven_r = subj$breakeven_r, subject_mean_r_2014_2020 = mean(r$rating))
  write.csv(out, file.path(root, "data", "private", "anomaly_ratings_comparison.csv"), row.names = FALSE)
  cat("\nRatings comparison written to data/private/anomaly_ratings_comparison.csv (not published).\n")
}
