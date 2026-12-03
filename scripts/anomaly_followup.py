#!/usr/bin/env python3
"""Follow-up analyses F1-F5: why I sit below Professors in my unit.

Pre-registered in docs/rebuttal_prereg.md ("Follow-up analyses" and the change-log implementation notes).
Usage:
  python3 scripts/anomaly_followup.py

Uses the salary-replay engine of analysis 3 (scripts/anomaly_replay.py): same scale, SIU, v_t, proration and
inputs. It checks that it reproduces analysis 3's baseline and scenario (b) before doing anything else.

Reads:
- data/rebuttal_parameters.csv, data/raw/documents_manifest.csv      (public parameters, hash-checked)
- data/raw/salary-disclosure-YYYY_*.html                              (public disclosures, archived)
- data/private/subject_*.csv                                          (my records; private)
- data/private/followup_comparators.csv                               (comparator list and roles; private)
- analysis_output/anomaly_replay.csv                                  (analysis 3, for the engine check)

Writes:
- data/private/followup_comparator_paths.csv     (inferred ratings, awards, residuals per person-year; PRIVATE)
- analysis_output/anomaly_followup.csv            (my own figures and anonymous aggregates only)
- analysis_output/anomaly_followup.tex            (macros FU*)
- analysis_output/anomaly_table_grid.tex          (F1)
- analysis_output/anomaly_table_comparators.tex   (F2/F3, aggregated)
"""

from __future__ import annotations

import csv
import glob
import hashlib
import html
import re
from statistics import mean, median

import anomaly_common as ac

PARAMS = ac.ROOT / "data" / "rebuttal_parameters.csv"
MANIFEST = ac.ROOT / "data" / "raw" / "documents_manifest.csv"
DOCS = ac.ROOT / "data" / "raw" / "documents"
RAW = ac.ROOT / "data" / "raw"
COMP_IN = ac.PRIVATE / "followup_comparators.csv"
COMP_OUT = ac.PRIVATE / "followup_comparator_paths.csv"
OUT_CSV = ac.OUT_DIR / "anomaly_followup.csv"
OUT_TEX = ac.OUT_DIR / "anomaly_followup.tex"
OUT_GRID = ac.OUT_DIR / "anomaly_table_grid.tex"
OUT_COMP = ac.OUT_DIR / "anomaly_table_comparators.tex"

FIRST, LAST, SENS_LAST = 2015, 2025, 2026
PAY_END = (2026, 11)
GRID = [round(0.05 * i, 2) for i in range(41)]          # overall R under 40/40/20 (MoA 13.5.5(a))
ELIG, ELIG_SENS = 1.75, 1.85                             # OPA eligibility (pre-registered)
RESID_FLAG = 0.5                                         # |residual| > 0.5 SIU is flagged
REOPENER = (1.03 * 1.02) / (1.01 * 1.01)                 # 2022-23 reopener factor on the 2023 base
RETRO_2023 = 1.03 / 1.01 - 1                             # retroactive payment in 2023, x B(2022)
STIPEND = {2019: 500.0, 2020: 500.0}                     # my $1,000/yr stipend, Jul 2019-Jun 2020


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


def disclosures(surnames: set[str]) -> dict:
    """{(SURNAME, GIVEN): {year: (title, paid)}} from the archived public disclosure pages."""
    out: dict = {}

    def clean(c):
        return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", c))).strip()

    for path in sorted(glob.glob(str(RAW / "salary-disclosure-*_retrieved-*.html"))):
        year = int(re.search(r"salary-disclosure-(\d{4})", path).group(1))
        text = open(path, encoding="utf-8", errors="replace").read()
        for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", text, flags=re.I | re.S):
            cells = [clean(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, flags=re.I | re.S)]
            if len(cells) >= 5 and cells[0].upper() in surnames:
                paid = float(cells[3].replace("$", "").replace(",", "").replace(" ", ""))
                out.setdefault((cells[0].upper(), cells[1].upper()), {})[year] = (cells[2], paid)
    return out


def main() -> None:
    params = read(PARAMS)
    check_sources(params)
    f = {r["name"]: float(r["value"]) for r in params if ";" not in r["value"]}
    years = range(FIRST, SENS_LAST + 1)
    scale = {t: f[f"scale_{t}"] for t in years}
    siu = {t: f[f"siu_{t}"] for t in years}
    paid_scale = dict(scale)
    paid_scale[2022], paid_scale[2023] = f["scale_paid_2022"], f["scale_paid_2023"]
    t1 = {t: f[f"professorial_t1_{t}"] for t in years}
    t2 = {t: f[f"professorial_t2_{t}"] for t in years}

    share_lo, share_mid, share_hi = f["health_share_below_t1"], f["health_share_t1_t2"], f["health_share_above_t2"]
    p_h = 0.25 + 0.25 * (share_lo + share_mid) + 0.5 * share_lo
    rbar_adj = f["r_health_faculty"] - 0.75 * share_mid - 1.25 * share_hi
    k3 = p_h / rbar_adj
    v3 = {t: siu[t] * k3 for t in years}
    opa_rate = 0.1 * p_h / 0.2                     # expected awards per eligible member-year

    # ---- My records (private inputs; only my own figures leave this script).
    ratings = {int(r["evaluation_year"]): float(r["actual_r"]) for r in read(ac.PRIVATE / "subject_ratings_by_year.csv")}
    find = {r["item"]: r for r in read(ac.PRIVATE / "subject_inbox_findings.csv")}
    start_salary = float(find["starting_salary"]["value"])
    start_month = int(find["start_date"]["value"][5:7])
    history = read(ac.PRIVATE / "subject_salary_history.csv")
    annual = {int(h["effective_date"][:4]): h for h in history if h["reason"] == "Annual Salary Increase"}
    other_may = [h for h in history if h["effective_date"][5:] == "05-01" and h["reason"] != "Annual Salary Increase"]
    actual = {min(annual) - 1: float(annual[min(annual)]["base_before"])}
    pre_reopener = {}
    for t, h in annual.items():
        actual[t] = float(h["base_after"])
        pre_reopener[t] = float(h["base_after"])
    for h in other_may:
        actual[int(h["effective_date"][:4])] = float(h["base_after"])
    v2 = {t: (float(h["base_after"]) - float(h["base_before"]) * (1 + paid_scale[t])) / ratings[t - 1]
          for t, h in annual.items()}
    v = {t: (v2[t] if t in v2 else v3[t]) for t in years}

    proration = {t: 1.0 for t in years}
    proration[FIRST] = (12 - (start_month - 1)) / 12 if start_month > 1 else 1.0

    def adj(r: float, s: float, t: int) -> float:
        return max(r - (0.0 if s < t1[t] else 0.75 if s < t2[t] else 1.25), 0.0)

    def merit(post: float, r: float, t: int, pro: float = 1.0) -> float:
        """Selective increase with 13.3.3(a) thresholds and 13.3.3(c) feathering."""
        a = adj(r, post, t)
        inc = v[t] * a * pro
        for thr in (t1[t], t2[t]):
            if post < thr < post + inc and a > 0:
                below = thr - post
                a_next = adj(r, thr, t)
                inc = below + (inc - below) * a_next / a
                post, a = thr, a_next
        return inc

    def replay(r_by_eval: dict, opa_add=None, last: int = LAST, start: float = start_salary, first: int = FIRST) -> dict:
        base, path = start, {}
        for t in range(first, last + 1):
            post = base * (1 + scale[t])
            base = post + merit(post, r_by_eval[t - 1], t, proration[t]) + (opa_add or {}).get(t, 0.0)
            path[t] = base
        return path

    # ---- Engine check against analysis 3 (must agree to the cent).
    a3 = {r["key"]: r for r in read(ac.OUT_DIR / "anomaly_replay.csv")}
    baseline = replay(ratings)
    for t in range(FIRST, LAST + 1):
        if abs(baseline[t] - float(a3[str(t)]["replay_best"])) > 0.01:
            raise SystemExit(f"engine differs from analysis 3 baseline in {t}")
    unit = f["r_unit_target"]
    r_b = {y: (max(x, unit) if y >= FIRST - 1 else x) for y, x in ratings.items()}
    if abs(replay(r_b)[LAST] - baseline[LAST] - float(a3["b"]["diff2025"])) > 0.01:
        raise SystemExit("engine differs from analysis 3 scenario (b)")

    # ---- Leave terms implied by my disclosures (public) against my Workday bases (private).
    mine = disclosures({"WALLACE"})
    my_paid = {y: p for (s, g), d in mine.items() if g.startswith("JAMES") for y, (_, p) in d.items()}

    def model_paid(y: int) -> float:
        p = actual[y - 1] / 3 + 2 * actual[y] / 3 + STIPEND.get(y, 0.0)
        return p + (RETRO_2023 * actual[2022] if y == 2023 else 0.0)

    fit = {y: my_paid[y] - model_paid(y) for y in range(2019, 2026)}
    parental_frac = 1 + fit[2022] / (3 * actual[2022] / 12)
    sab_frac = 1 + fit[2024] / (4 * actual[2024] / 12)
    sab_check = model_paid(2025) - (1 - sab_frac) * (4 * actual[2024] + 4 * actual[2025]) / 12 - my_paid[2025]
    if abs(fit[2020]) > 2 or abs(fit[2021]) > 2:
        raise SystemExit("disclosure model does not reproduce my 2020/2021 pay")

    def frac(y: int, m: int) -> float:
        if y == 2022 and 5 <= m <= 7:
            return parental_frac
        if (y, m) >= (2024, 9) and (y, m) <= (2025, 8):
            return sab_frac
        return 1.0

    def pay_lost(diff: dict, last_replayed: int) -> float:
        d = dict(diff)
        for y in range(last_replayed + 1, PAY_END[0] + 1):
            d[y] = d[y - 1] * (1 + scale[y])
        total, y, m = 0.0, FIRST, 5
        while (y, m) <= PAY_END:
            total += d[y if m >= 5 else y - 1] / 12 * frac(y, m)
            y, m = (y, m + 1) if m < 12 else (y + 1, 1)
        return total

    def opa_path(r_by_eval: dict, variant: str, thr: float, last: int) -> dict:
        out, blocked = {}, set()
        for t in range(FIRST, last + 1):
            if r_by_eval[t - 1] >= thr - 1e-9 and variant != "none":
                if variant == "expected":
                    out[t] = opa_rate * siu[t]
                elif t not in blocked:
                    out[t] = siu[t]
                    blocked |= {t + 1, t + 2}
        return out

    def outcome(r_by_eval: dict, opa_add=None) -> dict:
        p25 = replay(r_by_eval, opa_add)
        b25 = {t: p25[t] - baseline[t] for t in p25}
        base26 = replay(ratings, last=SENS_LAST)
        p26 = replay(r_by_eval, opa_add, last=SENS_LAST)
        return dict(diff2025=b25[LAST], pay=pay_lost(b25, LAST),
                    diff2026=p26[SENS_LAST] - base26[SENS_LAST],
                    pay26=pay_lost({t: p26[t] - base26[t] for t in p26}, SENS_LAST))

    # ---- F1. The rating grid.
    def setr(keys, value, src=ratings):
        return {y: (value if y in keys else x) for y, x in src.items()}

    r_b1 = {y: (1.5 if y == FIRST - 1 else 1.75 if y >= FIRST else x) for y, x in ratings.items()}
    teach_overall = round(0.4 * 1.75 + 0.4 * 1.5 + 0.2 * 1.5, 2)
    r_b3 = setr({2024, 2025}, teach_overall)          # 2023-24 review governs 1 May 2025 and 2026
    r_b3s = setr({2023, 2024}, teach_overall)         # sensitivity: governs 1 May 2024 and 2025
    scen = {"b": ("(b) Unit-average target: below 1.60 raised to 1.60", r_b),
            "b1": ("(b1) One step higher throughout (1.75; 1.5 in 2015)", r_b1),
            "b3": ("(b3) Teaching 1.75 for the 2023--24 review (overall 1.60)", r_b3),
            "b3s": ("\\quad sensitivity: that review governs 2024 and 2025", r_b3s)}
    f1 = {}
    for key, (label, r) in scen.items():
        for variant in ("none", "expected", "upper"):
            for thr_key, thr in (("main", ELIG), ("sens", ELIG_SENS)):
                if variant == "none" and thr_key == "sens":
                    continue
                o25 = opa_path(r, variant, thr, LAST)
                o26 = opa_path(r, variant, thr, SENS_LAST)
                p25 = replay(r, o25)
                base26 = replay(ratings, last=SENS_LAST)
                p26 = replay(r, o26, last=SENS_LAST)
                d25 = {t: p25[t] - baseline[t] for t in p25}
                d26 = {t: p26[t] - base26[t] for t in p26}
                f1[(key, variant, thr_key)] = dict(
                    label=label, diff2025=d25[LAST], pay=pay_lost(d25, LAST),
                    pay26=pay_lost(d26, SENS_LAST), awards=len(o25),
                    eligible=sum(1 for t in range(FIRST, LAST + 1) if r[t - 1] >= thr - 1e-9))

    # ---- F4. Zero-sum mechanics (illustration).
    merit_15 = sum(v[t] * 1.5 for t in range(2016, LAST + 1))
    merit_175 = sum(v[t] * 1.75 for t in range(2016, LAST + 1))
    r_175_from16 = {y: (1.75 if y >= 2015 else x) for y, x in ratings.items()}
    ten_year = replay(r_175_from16)[LAST] - baseline[LAST]
    r_170 = {y: (1.70 if y >= 2015 else x) for y, x in ratings.items()}
    cliff_170 = replay(r_170, opa_path(r_170, "expected", ELIG, LAST))[LAST] - baseline[LAST]
    cliff_175 = replay(r_175_from16, opa_path(r_175_from16, "expected", ELIG, LAST))[LAST] - baseline[LAST]
    dilution = 0.25 / (rbar_adj + 0.25)               # v falls by this when every other rating rises 0.25

    # ---- F5. The 2017 increase (deconvolution anchored at my documented 1 May 2018 base).
    b18 = actual[2018]
    b17 = 3 * my_paid[2018] - 2 * b18
    b16 = 3 * my_paid[2017] - 2 * b17
    inc17 = b17 - b16
    rules17 = b16 * scale[2017] + v3[2017] * ratings[2016]
    excess17 = inc17 - rules17
    resid = {2018: b18 - b17 * (1 + scale[2018]) - v3[2018] * ratings[2017]}
    for t in range(2019, LAST + 1):
        resid[t] = pre_reopener[t] - actual[t - 1] * (1 + paid_scale[t]) - v3[t] * ratings[t - 1]
    max_other = max(abs(x) / siu[t] for t, x in resid.items())
    f5_consistent = excess17 > RESID_FLAG * siu[2017] and max_other <= RESID_FLAG
    replay16 = replay(ratings, last=2016)[2016]

    # ---- F2. Comparator paths (person-level results stay private).
    comps = read(COMP_IN)
    disc = disclosures({c["surname"].upper() for c in comps})
    gp = {}                                     # growth factor to 1 May 2025 for an amount added in salary year t

    def growth(t: int, include_t: bool) -> float:
        g = REOPENER if (include_t and t == 2023) else 1.0
        for s in range(t + 1, LAST + 1):
            g *= (1 + paid_scale[s]) * (REOPENER if s == 2023 else 1.0)
        return g

    def infer(series: dict) -> dict:
        """Deconvolve bases and infer grid R, OPA and residual for each year (rules 1-5)."""
        ys = sorted(series)
        missing = set()
        for y in ys:
            prev = y - 1
            if prev in series and series[y][1] < series[prev][1]:
                missing.add(y)                      # pay fell: leave or partial pay (implementation note)
        chains, cur = [], []
        for y in range(min(ys), max(ys) + 1):
            if y in series and y not in missing and (not cur or cur[-1] == y - 1):
                cur.append(y)
            else:
                if cur:
                    chains.append(cur)
                cur = [y] if (y in series and y not in missing) else []
        if cur:
            chains.append(cur)
        rows = {}
        for chain in chains:
            base = {chain[0]: series[chain[0]][1]}
            rows[chain[0]] = dict(year=chain[0], base=base[chain[0]], kind="anchor")
            for i, y in enumerate(chain[1:], start=1):
                retro = RETRO_2023 * base[y - 1] if y == 2023 else 0.0
                base[y] = (3 * (series[y][1] - retro) - base[y - 1]) / 2
                pre = base[y] / (REOPENER if y == 2023 else 1.0)
                inc = pre - base[y - 1] * (1 + paid_scale[y])
                post = base[y - 1] * (1 + paid_scale[y])
                if post >= t1[y]:
                    raise SystemExit("a comparator base reaches T1; extend the inference before running")
                best = None
                for opa in (0, 1):
                    cand = min(((abs(inc - v[y] * r - opa * siu[y]), r) for r in GRID))
                    if opa == 0 and cand[0] <= RESID_FLAG * siu[y]:
                        best = (cand[1], 0)
                        break
                    if best is None or cand[0] < abs(inc - v[y] * best[0] - best[1] * siu[y]):
                        best = (cand[1], opa)
                r, opa = best
                res = inc - v[y] * r - opa * siu[y]
                rows[y] = dict(year=y, base=base[y], kind="low" if i <= 2 else "clean", r=r, opa=opa,
                               resid=res, flag=abs(res) > RESID_FLAG * siu[y], increase=inc)
        for y in missing:
            rows[y] = dict(year=y, base=None, kind="missing")
        return rows

    paths = {}
    priv_rows = []
    for c in comps:
        key = (c["surname"].upper(), c["given"].upper())
        series = {y: x for y, x in disc[key].items() if 2011 <= y <= LAST}
        rows = infer(series)
        paths[c["label"]] = dict(meta=c, rows=rows, series=series)
        for y in sorted(rows):
            r = rows[y]
            priv_rows.append(dict(label=c["label"], year=y, title=series.get(y, ("",))[0], paid=series.get(y, (None, ""))[1],
                                  kind=r["kind"], base=round(r["base"], 2) if r.get("base") else "",
                                  increase=round(r.get("increase", 0), 2) if "increase" in r else "",
                                  r=r.get("r", ""), opa=r.get("opa", ""),
                                  resid=round(r["resid"], 2) if "resid" in r else "", flag=r.get("flag", "")))
    with COMP_OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(priv_rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(priv_rows)

    # My own increases (exact, Workday) for the decomposition: R 1.5, residual against v (zero by construction 2019+).
    my_inc = {t: pre_reopener[t] - actual[t - 1] * (1 + paid_scale[t]) for t in range(2019, LAST + 1)}
    my_res = {t: my_inc[t] - v[t] * ratings[t - 1] for t in my_inc}

    def decompose(p) -> dict | None:
        rows = p["rows"]
        b25 = rows.get(LAST, {}).get("base")
        if b25 is None:
            return None
        gap = b25 - actual[LAST]
        common = sorted(y for y, r in rows.items() if r["kind"] == "clean" and y in my_inc)
        if not common:
            return dict(gap=gap, possible=False)
        y0 = common[0] - 1
        if rows.get(y0, {}).get("base") is None:
            return dict(gap=gap, possible=False)
        start = (rows[y0]["base"] - actual[y0]) * growth(y0, False)
        rat = sum((rows[t]["r"] - ratings[t - 1]) * v[t] * growth(t, True) for t in common)
        awd = sum(rows[t]["opa"] * siu[t] * growth(t, True) for t in common)
        oth = sum((rows[t]["resid"] - my_res[t]) * growth(t, True) for t in common)
        return dict(gap=gap, possible=True, start=start, ratings=rat, awards=awd, other=oth,
                    unattributed=gap - start - rat - awd - oth, y0=y0, n=len(common))

    def r_path(p, clean_only: bool) -> dict:
        return {y - 1: (r["r"], r["opa"]) for y, r in p["rows"].items()
                if "r" in r and (r["kind"] == "clean" or not clean_only)}

    same_day = [lab for lab, p in paths.items() if p["meta"]["group"] == "same_day"]
    cohort = [lab for lab, p in paths.items() if p["meta"]["group"] == "cohort"]

    def rated_like(labels, clean_only=False) -> dict:
        rp = [r_path(paths[l], clean_only) for l in labels]
        r_new, opa_add = dict(ratings), {}
        for y in range(FIRST - 1, LAST):
            vals = [d[y] for d in rp if y in d]
            if vals:
                r_new[y] = mean(x[0] for x in vals)
                o = mean(x[1] for x in vals)
                if o:
                    opa_add[y + 1] = o * siu[y + 1]
        out = outcome(r_new, opa_add)
        out["years"] = sum(1 for y in range(FIRST - 1, LAST) if any(y in d for d in rp))
        return out

    f3 = {}
    for lab in same_day:
        f3[lab] = rated_like([lab])
        f3[lab + "_clean"] = rated_like([lab], clean_only=True)
    f3["avg"] = rated_like(same_day)
    f3["avg_clean"] = rated_like(same_day, clean_only=True)

    summ = {}
    for lab, p in paths.items():
        rows = p["rows"]
        inferred = [r for r in rows.values() if "r" in r]
        clean = [r for r in inferred if r["kind"] == "clean"]
        use = clean or inferred
        rs = [r["r"] for r in use]
        start_est = None
        hire = p["meta"]["hire_year"]
        first = min(p["series"])
        if hire and first - int(hire) <= 1:
            start_est = p["series"][first][1]
        summ[lab] = dict(n_inferred=len(inferred), n_clean=len(clean), n_missing=sum(1 for r in rows.values() if r["kind"] == "missing"),
                         median_r=median(rs) if rs else None,
                         share_ge_175=(sum(1 for x in rs if x >= 1.75) / len(rs)) if rs else None,
                         opas=sum(r["opa"] for r in inferred), flags=sum(1 for r in inferred if r["flag"]),
                         first=first, start=start_est, decomp=decompose(p), base25=rows.get(LAST, {}).get("base"))

    # ---- Public CSV: my figures and anonymous aggregates only.
    pub = []
    for (key, variant, thr_key), x in f1.items():
        pub.append(dict(analysis="F1", item=f"{key}:{variant}:{thr_key}", value_2025=round(x["diff2025"], 2),
                        pay_lost=round(x["pay"], 2), pay_lost_incl_2026=round(x["pay26"], 2), note=f"awards={x['awards']}"))
    for k, x in f3.items():
        nm = k if k.startswith("avg") else ("same_day_" + str(same_day.index(k.split("_")[0]) + 1) + ("_clean" if k.endswith("_clean") else ""))
        pub.append(dict(analysis="F3", item=nm, value_2025=round(x["diff2025"], 2), pay_lost=round(x["pay"], 2),
                        pay_lost_incl_2026=round(x["pay26"], 2), note=f"years={x['years']}"))
    coh = [summ[l] for l in cohort]
    pub.append(dict(analysis="F2", item="cohort_aggregate", value_2025="", pay_lost="", pay_lost_incl_2026="",
                    note=f"n={len(coh)}; inferred={sum(s['n_inferred'] for s in coh)}; clean={sum(s['n_clean'] for s in coh)}; "
                         f"flags={sum(s['flags'] for s in coh)}; awards={sum(s['opas'] for s in coh)}"))
    pub.append(dict(analysis="F5", item="excess_2017", value_2025=round(excess17, 2), pay_lost="", pay_lost_incl_2026="",
                    note=f"siu={excess17 / siu[2017]:.3f}; consistent={f5_consistent}"))
    with OUT_CSV.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(pub[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(pub)

    # ---- F1 table.
    g = ["% Generated by scripts/anomaly_followup.py. Do not edit."]
    for key in ("b", "b1", "b3", "b3s"):
        lab = f1[(key, "none", "main")]["label"]
        cells = []
        for variant in ("none", "expected", "upper"):
            x = f1[(key, variant, "main")]
            cells.append(f"{money(x['diff2025'])} & {money(x['pay'])}")
        g.append(f"{lab} & " + " & ".join(cells) + " \\\\")
    g.append("(b2) 1.75 from the year my components matched Associate means & \\multicolumn{6}{l}{Not run: no source for component means by rank} \\\\")
    OUT_GRID.write_text("\n".join(g) + "\n", encoding="utf-8")

    # ---- F2/F3 table (named same-day comparators as comparisons; cohort as a group).
    names = {lab: paths[lab]["meta"]["public_name"] for lab in same_day}
    name_macro = {lab: "\\FUName" + ["One", "Two"][i] + "{}" for i, lab in enumerate(same_day)}
    t = ["% Generated by scripts/anomaly_followup.py. Do not edit."]
    for lab in same_day:
        d = summ[lab]["decomp"]
        if d and d["possible"]:
            t.append(f"{name_macro[lab]} & {money(d['gap'])} & {money(d['start'])} & {money(d['ratings'])} & "
                     f"{money(d['awards'])} & {money(d['other'])} & {money(d['unattributed'])} \\\\")
        else:
            t.append(f"{name_macro[lab]} & {money(d['gap']) if d else '--'} & \\multicolumn{{5}}{{l}}{{Not possible: no clean year in common}} \\\\")
    cd = [summ[l]["decomp"] for l in cohort if summ[l]["decomp"] and summ[l]["decomp"]["possible"]]
    if cd:
        t.append("\\midrule")
        t.append(f"Cohort comparators (mean of {len(cd)}) & {money(mean(x['gap'] for x in cd))} & {money(mean(x['start'] for x in cd))} & "
                 f"{money(mean(x['ratings'] for x in cd))} & {money(mean(x['awards'] for x in cd))} & "
                 f"{money(mean(x['other'] for x in cd))} & {money(mean(x['unattributed'] for x in cd))} \\\\")
    OUT_COMP.write_text("\n".join(t) + "\n", encoding="utf-8")

    # ---- Macros.
    def pct(x):
        return f"{100 * x:.0f}"

    m = {"FUTeachOverall": f"{teach_overall:.2f}", "FUElig": f"{ELIG:.2f}", "FUEligSens": f"{ELIG_SENS:.2f}",
         "FUOPARate": f"{opa_rate:.2f}", "FUParentalPct": pct(parental_frac), "FUSabPct": pct(sab_frac),
         "FUSabCheck": money(sab_check), "FUFitTwenty": money(fit[2020]), "FUFitTwentyOne": money(fit[2021]),
         "FUFitTwentyThree": money(fit[2023]), "FUNineteenShort": money(-fit[2019]),
         "FUMeritOneFive": money(merit_15), "FUMeritOneSevenFive": money(merit_175),
         "FUTenYear": money(ten_year), "FUCliffLow": money(cliff_170), "FUCliffHigh": money(cliff_175),
         "FUDilution": pct(dilution), "FUVPoint": money(v[LAST]), "FUVPointRatio": f"{v[LAST] / siu[LAST]:.3f}",
         "FUSIUTwentyFive": money(siu[LAST]),
         "FUBSixteen": money(b16), "FUBSeventeen": money(b17), "FUBEighteen": money(b18),
         "FUReplaySixteen": money(replay16), "FUIncSeventeen": money(inc17), "FURulesSeventeen": money(rules17),
         "FUExcessSeventeen": money(excess17), "FUExcessSIU": f"{excess17 / siu[2017]:.2f}",
         "FUResidEighteen": money(resid[2018]), "FUMaxOtherSIU": f"{max_other:.2f}",
         "FUFiveVerdict": "consistent" if f5_consistent else "not consistent",
         "FUHalfSIUSeventeen": money(RESID_FLAG * siu[2017])}
    for key, n in (("b", "B"), ("b1", "BOne"), ("b3", "BThree"), ("b3s", "BThreeS")):
        for variant, vn in (("none", "None"), ("expected", "Exp"), ("upper", "Up")):
            x = f1[(key, variant, "main")]
            m[f"FU{n}{vn}Diff"] = money(x["diff2025"])
            m[f"FU{n}{vn}Pay"] = money(x["pay"])
            m[f"FU{n}{vn}PaySix"] = money(x["pay26"])
            m[f"FU{n}{vn}Awards"] = str(x["awards"])
            if variant != "none":
                s = f1[(key, variant, "sens")]
                m[f"FU{n}{vn}SensDiff"] = money(s["diff2025"])
    # Named same-day comparators: only the comparisons the report uses (no per-year, leave, role or residual detail).
    for i, lab in enumerate(same_day):
        n = ["One", "Two"][i]
        s, x, xc = summ[lab], f3[lab], f3[lab + "_clean"]
        clean_rs = [r["r"] for r in paths[lab]["rows"].values() if r.get("kind") == "clean"]
        m[f"FUName{n}"] = names[lab]
        m[f"FUMedR{n}"] = f"{median(clean_rs):.2f}" if clean_rs else "--"
        m[f"FUClean{n}"] = str(s["n_clean"])
        m[f"FUGap{n}"] = money(s["decomp"]["gap"]) if s["decomp"] else "--"
        m[f"FURated{n}Diff"] = money(x["diff2025"])
        m[f"FURated{n}Pay"] = money(x["pay"])
        m[f"FURated{n}CleanDiff"] = money(xc["diff2025"])
    m["FUOPAsSameDay"] = str(sum(summ[l]["opas"] for l in same_day))
    m["FURatedAvgDiff"] = money(f3["avg"]["diff2025"])
    m["FURatedAvgPay"] = money(f3["avg"]["pay"])
    m["FURatedAvgPaySix"] = money(f3["avg"]["pay26"])
    m["FURatedAvgCleanDiff"] = money(f3["avg_clean"]["diff2025"])
    m["FUCohortN"] = str(len(cohort))
    m["FUCohortClean"] = str(sum(summ[l]["n_clean"] for l in cohort))
    m["FUCohortFlags"] = str(sum(summ[l]["flags"] for l in cohort))
    m["FUCohortOPAs"] = str(sum(summ[l]["opas"] for l in cohort))
    m["FUCohortMedR"] = f"{median([summ[l]['median_r'] for l in cohort if summ[l]['median_r'] is not None]):.2f}"
    m["FUCohortStarts"] = str(sum(1 for l in cohort if summ[l]["start"]))
    m["FUSameDayStarts"] = str(sum(1 for l in same_day if summ[l]["start"]))
    m["FUCohortDecomp"] = str(len(cd))
    lines = ["% Generated by scripts/anomaly_followup.py. Do not edit."]
    lines += [f"\\newcommand{{\\{k}}}{{{v_}}}" for k, v_ in m.items()]
    OUT_TEX.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # ---- Console (no colleague figures).
    print(f"Disclosure model fit: 2020 {fit[2020]:+.2f}, 2021 {fit[2021]:+.2f}, 2023 {fit[2023]:+.2f}; "
          f"parental {parental_frac:.3f}, sabbatical {sab_frac:.3f} (2025 check {sab_check:+.2f}); 2019 shortfall {-fit[2019]:.0f}")
    for (key, variant, thr_key), x in f1.items():
        print(f"F1 {key:4s} {variant:8s} {thr_key}: 2025 {x['diff2025']:9.2f}  pay {x['pay']:10.2f}  incl 2026 {x['pay26']:10.2f}  awards {x['awards']}")
    print(f"F3 average: 2025 {f3['avg']['diff2025']:.2f}, pay {f3['avg']['pay']:.2f}; clean-only {f3['avg_clean']['diff2025']:.2f}")
    print(f"F5: B16 {b16:.0f} (replay {replay16:.0f}), B17 {b17:.0f}, increase {inc17:.0f}, rules {rules17:.0f}, "
          f"excess {excess17:.0f} ({excess17 / siu[2017]:.2f} SIU), 2018 resid {resid[2018]:.0f}, max other {max_other:.2f} SIU -> "
          f"{'consistent' if f5_consistent else 'not consistent'}")


if __name__ == "__main__":
    main()
