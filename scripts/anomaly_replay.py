#!/usr/bin/env python3
"""Analysis 3: counterfactual salary path ("What each claim is worth").

Pre-registered in docs/rebuttal_prereg.md (analysis 3). Usage:
  python3 scripts/anomaly_replay.py

Model (MoA 13.2.2, 13.3, 13.4), for each salary year beginning 1 May t, from the starting salary:
  base_t = base_{t-1} * (1 + scale_t) + v_t * adjusted R_t * proration_t + OPA_t + other_t

Reads:
- data/rebuttal_parameters.csv                 (scale, SIU, Table 5.6-5.9 values; public)
- data/raw/documents_manifest.csv              (source hashes, checked on every run)
- data/private/subject_salary_history.csv      (my Workday compensation events; private)
- data/private/subject_ratings_by_year.csv     (my R by evaluation year; private)
- data/private/subject_opas.csv                (my OPAs; private)
- data/private/subject_inbox_findings.csv      (starting salary and start date; private)

Writes (my own figures only; no colleague data):
- analysis_output/anomaly_replay.csv
- analysis_output/anomaly_replay.tex           (macros)
- analysis_output/anomaly_table_replay.tex     (validation, year by year)
- analysis_output/anomaly_table_claims.tex     (what each claim is worth)
"""

from __future__ import annotations

import csv
import hashlib

import anomaly_common as ac

PARAMS = ac.ROOT / "data" / "rebuttal_parameters.csv"
MANIFEST = ac.ROOT / "data" / "raw" / "documents_manifest.csv"
DOCS = ac.ROOT / "data" / "raw" / "documents"
OUT_CSV = ac.OUT_DIR / "anomaly_replay.csv"
OUT_TEX = ac.OUT_DIR / "anomaly_replay.tex"
OUT_VAL = ac.OUT_DIR / "anomaly_table_replay.tex"
OUT_CLAIMS = ac.OUT_DIR / "anomaly_table_claims.tex"

FIRST, LAST = 2015, 2025          # salary years replayed (1 May)
PAY_END_YEAR, PAY_END_MONTH = 2026, 11   # pay lost counted through 30 November 2026
VALIDATION_TOL = 0.02
LEAVE_MONTHS_PARENTAL = (2022, 5, 7)     # May-July 2022, as stated in the pre-registration
SABBATICAL_MONTHS, SABBATICAL_PAY = 8, 0.85


def read(path):
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def money(x: float) -> str:
    return ("$-$" if x < -0.5 else "") + "\\$" + f"{abs(x):,.0f}".replace(",", "{,}")


def check_sources(params) -> None:
    manifest = {r["document"]: r for r in read(MANIFEST)}
    for doc in sorted({p["source"] for p in params} - {"unit_rating_mean"}):
        m = manifest[doc]
        if hashlib.sha256((DOCS / m["file"]).read_bytes()).hexdigest() != m["sha256"]:
            raise SystemExit(f"{doc}: archived file does not match its SHA-256")


def rank_on(year: int) -> str:
    """Rank on 1 May of salary year `year`: Associate from 1 July 2019, Professor from 1 July 2025."""
    return "assistant" if year <= 2019 else ("associate" if year <= 2025 else "professor")


def main() -> None:
    params = read(PARAMS)
    check_sources(params)
    f = {r["name"]: float(r["value"]) for r in params if ";" not in r["value"]}
    opa_dist_assoc = [float(x) for x in next(r for r in params if r["name"] == "opa_dist_associate")["value"].split(";")]

    scale = {t: f[f"scale_{t}"] for t in range(FIRST, 2027)}
    siu = {t: f[f"siu_{t}"] for t in range(FIRST, 2027)}
    t1_min = f["t1_min_2015_2026"]

    # Source 3: public approximation of the dollar value of an adjusted R of 1.0.
    share_lo, share_mid, share_hi = f["health_share_below_t1"], f["health_share_t1_t2"], f["health_share_above_t2"]
    p_h = 0.25 + 0.25 * (share_lo + share_mid) + 0.5 * share_lo
    rbar_adj = f["r_health_faculty"] - 0.75 * share_mid - 1.25 * share_hi
    k3 = p_h / rbar_adj
    v3 = {t: siu[t] * k3 for t in siu}

    # Private inputs.
    ratings = {int(r["evaluation_year"]): float(r["actual_r"]) for r in read(ac.PRIVATE / "subject_ratings_by_year.csv")}
    opas = sum(int(r["opa_count"]) for r in read(ac.PRIVATE / "subject_opas.csv"))
    find = {r["item"]: r for r in read(ac.PRIVATE / "subject_inbox_findings.csv")}
    start_salary = float(find["starting_salary"]["value"])
    start_month = int(find["start_date"]["value"][5:7])
    history = read(ac.PRIVATE / "subject_salary_history.csv")
    annual = {int(h["effective_date"][:4]): h for h in history if h["reason"] == "Annual Salary Increase"}
    other_events = [h for h in history if h["effective_date"][5:] == "05-01" and h["reason"] != "Annual Salary Increase"]

    # Actual base in effect from 1 May of each year (after every 1 May event).
    actual = {int(annual[min(annual)]["effective_date"][:4]) - 1: float(annual[min(annual)]["base_before"])}
    for t, h in annual.items():
        actual[t] = float(h["base_after"])
    for h in other_events:
        actual[int(h["effective_date"][:4])] = float(h["base_after"])

    # Source 2: backed out from my own annual increases, using the scale as paid on that date.
    paid_scale = dict(scale)
    paid_scale[2022], paid_scale[2023] = f["scale_paid_2022"], f["scale_paid_2023"]
    v2 = {}
    for t, h in annual.items():
        r = ratings[t - 1]
        merit = float(h["base_after"]) - float(h["base_before"]) * (1 + paid_scale[t])
        v2[t] = merit / r
    v_best = {t: (v2[t] if t in v2 else v3[t]) for t in siu}
    v_source = {t: ("own raises" if t in v2 else "public approximation") for t in siu}

    proration = {t: 1.0 for t in range(FIRST, LAST + 1)}
    proration[FIRST] = (12 - (start_month - 1)) / 12 if start_month > 1 else 1.0   # served Sep-Dec 2014 = 4/12

    def replay(r_by_eval: dict, v: dict, start: float = start_salary, first: int = FIRST, opa_add=None) -> dict:
        base, path = start, {}
        for t in range(first, LAST + 1):
            post_scale = base * (1 + scale[t])
            if post_scale >= t1_min:
                raise SystemExit(f"{t}: salary reaches T1; adjusted-R rules and feathering would apply")
            base = post_scale + v[t] * r_by_eval[t - 1] * proration[t] + (opa_add or {}).get(t, 0.0)
            path[t] = base
        return path

    # ---- Validation (pre-registered): hire to 2025, source 3 only.
    val = replay(ratings, v3)
    val_best = replay(ratings, v_best)
    val_2025 = (val[LAST] - actual[LAST]) / actual[LAST]
    # Post hoc (labelled): from the documented 1 May 2018 base, where every later record exists.
    ph = replay(ratings, v3, start=actual[2018], first=2019)
    ph_2025 = (ph[LAST] - actual[LAST]) / actual[LAST]
    gap_2018 = actual[2018] - val[2018]
    adj500 = 500 * (1 + scale[2018]) * (1 + scale[2019]) * (1 + scale[2020]) * (1 + scale[2021]) * \
        (1 + scale[2022]) * (1 + scale[2023]) * (1 + scale[2024]) * (1 + scale[2025])

    # ---- Counterfactual ratings.
    base_r = dict(ratings)
    leave_eval = LEAVE_MONTHS_PARENTAL[0]
    prev = [ratings[y] for y in range(leave_eval - 3, leave_eval)]
    r_a = dict(base_r)
    r_a[leave_eval] = sum(prev) / 3
    unit = f["r_unit_target"]
    rank_r = {"assistant": f["r_health_assistant"], "associate": f["r_health_associate"],
              "professor": f["r_health_professor"]}

    def with_b(r):
        return {y: (max(x, unit) if FIRST - 1 <= y <= LAST - 1 else x) for y, x in r.items()}

    def with_c(r):
        return {y: (rank_r[rank_on(y + 1)] if FIRST - 1 <= y <= LAST - 1 else x) for y, x in r.items()}

    peer_opas = sum(k * q for k, q in enumerate(opa_dist_assoc))
    top = max(ratings[y] for y in range(2014, 2021))
    opa_year = max(y for y in range(2014, 2021) if ratings[y] == top) + 1
    opa_main = {opa_year: peer_opas * siu[opa_year]}
    opa_sens = dict(opa_main)
    for t in range(2021, LAST + 1):
        opa_sens[t] = opa_sens.get(t, 0.0) + 0.1 * p_h * siu[t]

    baseline = replay(base_r, v_best)
    scen = {
        "a": ("(a) Parental-leave year rated at the prior three-year average", r_a, None),
        "b": (f"(b) Every rating below {unit:.2f} raised to {unit:.2f}", with_b(base_r), None),
        "c": ("(c) Every rating set to the Health average for my rank", with_c(base_r), None),
        "d": (f"(d) Expected OPAs ({peer_opas:.2f}, Associate Professor mean)", base_r, opa_main),
        "d_sens": ("(d) sensitivity: plus the MoA award rate, 2021--2025", base_r, opa_sens),
        "a+b": ("(a) then (b)", with_b(r_a), None),
        "a+b+d": ("(a), (b) then (d)", with_b(r_a), opa_main),
        "a+c": ("(a) then (c)", with_c(r_a), None),
        "a+c+d": ("(a), (c) then (d)", with_c(r_a), opa_main),
    }

    def months():
        y, m = FIRST, 5
        while (y, m) <= (PAY_END_YEAR, PAY_END_MONTH):
            yield y, m
            y, m = (y, m + 1) if m < 12 else (y + 1, 1)

    def pay_lost(diff: dict) -> tuple[float, float]:
        d = dict(diff)
        d[2026] = d[LAST] * (1 + scale[2026])
        total = sum(d[y if m >= 5 else y - 1] / 12 for y, m in months())
        # Largest possible reduction for leave months whose pay fraction or dates are not confirmed:
        # parental leave May-July 2022 at any pay fraction; sabbatical 8 months at 85% in 2024-25 or 2025-26.
        par = 3 * d[2022] / 12
        sab = SABBATICAL_MONTHS * (1 - SABBATICAL_PAY) * max(d[2024], d[2025], d[2026]) / 12
        return total, total - par - sab

    res = {}
    for key, (label, r, opa_add) in scen.items():
        path = replay(r, v_best, opa_add=opa_add)
        diff = {t: path[t] - baseline[t] for t in path}
        hi, lo = pay_lost(diff)
        res[key] = dict(label=label, diff2025=diff[LAST], pay_hi=hi, pay_lo=lo, first=min(
            (t for t in diff if abs(diff[t]) > 0.005), default=None))

    # ---- CSV (my own figures only).
    rows = []
    for t in range(FIRST, LAST + 1):
        rows.append(dict(kind="path", key=t, label=rank_on(t), actual=round(actual.get(t, float("nan")), 2) if t in actual else "",
                         replay_public=round(val[t], 2), replay_best=round(val_best[t], 2),
                         v_public=round(v3[t], 2), v_best=round(v_best[t], 2), v_source=v_source[t],
                         diff2025="", pay_lost_upper="", pay_lost_lower=""))
    for key, x in res.items():
        rows.append(dict(kind="claim", key=key, label=x["label"].replace("--", "-"), actual="", replay_public="",
                         replay_best="", v_public="", v_best="", v_source="", diff2025=round(x["diff2025"], 2),
                         pay_lost_upper=round(x["pay_hi"], 2), pay_lost_lower=round(x["pay_lo"], 2)))
    with OUT_CSV.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    # ---- Validation table.
    v = ["% Generated by scripts/anomaly_replay.py. Do not edit."]
    for t in range(FIRST, LAST + 1):
        a = actual.get(t)
        diff = f"{money(val[t] - a)} & {100 * (val[t] - a) / a:+.1f}\\%" if a else "-- & --"
        phc = f"{money(ph[t])}" if t in ph else "--"
        v.append(f"{t} & {money(a) if a else '--'} & {money(val[t])} & {diff} & {phc} & "
                 f"{v3[t] / siu[t]:.3f} & {(v2[t] / siu[t]) if t in v2 else float('nan'):.3f} \\\\".replace("nan", "--"))
    OUT_VAL.write_text("\n".join(v) + "\n", encoding="utf-8")

    # ---- Claims table.
    c = ["% Generated by scripts/anomaly_replay.py. Do not edit."]
    order = [("a", False), ("b", False), ("c", False), ("d", False), ("d_sens", False), None,
             ("a+b", True), ("a+b+d", True), None, ("a+c", True), ("a+c+d", True)]
    for item in order:
        if item is None:
            c.append("\\midrule")
            continue
        key, chain = item
        x = res[key]
        c.append(f"{'\\quad ' if chain else ''}{x['label']} & {money(x['diff2025'])} & "
                 f"{money(x['pay_lo'])} to {money(x['pay_hi'])} \\\\")
    c.append("\\midrule")
    c.append("(e) The 1.60 target & \\multicolumn{2}{l}{Not isolable (see text)} \\\\")
    OUT_CLAIMS.write_text("\n".join(c) + "\n", encoding="utf-8")

    # ---- Macros.
    names = {"a": "A", "b": "B", "c": "C", "d": "D", "d_sens": "DSens", "a+b": "AB", "a+b+d": "ABD",
             "a+c": "AC", "a+c+d": "ACD"}
    m = {"RPStart": money(start_salary), "RPStartYear": "2014", "RPFirst": FIRST, "RPLast": LAST,
         "RPActualLast": money(actual[LAST]), "RPValLast": money(val[LAST]),
         "RPValPct": f"{100 * val_2025:+.1f}", "RPValAbsPct": f"{100 * abs(val_2025):.1f}",
         "RPValPass": "passes" if abs(val_2025) <= VALIDATION_TOL else "fails",
         "RPValGap": money(actual[LAST] - val[LAST]),
         "RPPostLast": money(ph[LAST]), "RPPostPct": f"{100 * ph_2025:+.1f}", "RPPostAbsPct": f"{100 * abs(ph_2025):.1f}",
         "RPPostPass": "passes" if abs(ph_2025) <= VALIDATION_TOL else "fails",
         "RPActualEighteen": money(actual[2018]), "RPActualTwenty": money(actual[2020]), "RPValEighteen": money(val[2018]), "RPGapEighteen": money(gap_2018),
         "RPGapEighteenPct": f"{100 * gap_2018 / actual[2018]:.1f}",
         "RPFiveHundred": money(adj500), "RPKPublic": f"{k3:.3f}", "RPPH": f"{p_h:.2f}", "RPRbar": f"{rbar_adj:.4f}",
         "RPKOwnMin": f"{min(v2[t] / siu[t] for t in v2 if t <= LAST):.3f}",
         "RPKOwnMax": f"{max(v2[t] / siu[t] for t in v2 if t <= LAST):.3f}",
         "RPProration": f"{round(proration[FIRST] * 12)}/12", "RPTOne": money(t1_min),
         "RPPeerOPA": f"{peer_opas:.2f}", "RPOPAYear": opa_year, "RPOPAAward": money(opa_main[opa_year]),
         "RPLeaveEval": leave_eval, "RPLeavePrev": f"{sum(prev) / 3:.2f}", "RPUnit": f"{unit:.2f}"}
    for key, n in names.items():
        x = res[key]
        m[f"RPDiff{n}"] = money(x["diff2025"])
        m[f"RPPayHi{n}"] = money(x["pay_hi"])
        m[f"RPPayLo{n}"] = money(x["pay_lo"])
    lines = ["% Generated by scripts/anomaly_replay.py. Do not edit."]
    lines += [f"\\newcommand{{\\{k}}}{{{v_}}}" for k, v_ in m.items()]
    OUT_TEX.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"Validation (hire to {LAST}, public v): {100 * val_2025:+.2f}% -> {m['RPValPass']}; "
          f"post hoc from 2018: {100 * ph_2025:+.2f}% -> {m['RPPostPass']}")
    for key, x in res.items():
        print(f"{key:7s} 2025 {x['diff2025']:10.2f}  pay lost {x['pay_lo']:10.2f} to {x['pay_hi']:10.2f}")


if __name__ == "__main__":
    main()
