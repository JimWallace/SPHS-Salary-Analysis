#!/usr/bin/env python3
"""Analyses F7-F8: salary compression and position within the Professor rank.

Pre-registered in docs/rebuttal_prereg.md ("Further analyses F7-F8") before either was run.
Usage:
  python3 scripts/anomaly_compression.py

Reads:
- data/private/anomaly_inputs.csv             (model inputs; colleague rows are private)
- data/raw/salary-disclosure-YYYY_*.html      (public disclosures, archived)
- data/rebuttal_parameters.csv                (scale, floor, T1; hash-checked)
- data/private/subject_salary_history.csv     (my Workday bases)

Writes:
- data/private/compression_detail.csv         (person-level comparisons; PRIVATE)
- analysis_output/anomaly_compression.csv     (counts, shares and quartiles only)
- analysis_output/anomaly_compression.tex     (macros CP*)
- analysis_output/anomaly_table_compression.tex
"""

from __future__ import annotations

import csv
import glob
import hashlib
import html
import re
from statistics import median, quantiles

import anomaly_common as ac

PARAMS = ac.ROOT / "data" / "rebuttal_parameters.csv"
MANIFEST = ac.ROOT / "data" / "raw" / "documents_manifest.csv"
DOCS = ac.ROOT / "data" / "raw" / "documents"
RAW = ac.ROOT / "data" / "raw"
OUT_CSV = ac.OUT_DIR / "anomaly_compression.csv"
OUT_TEX = ac.OUT_DIR / "anomaly_compression.tex"
OUT_TAB = ac.OUT_DIR / "anomaly_table_compression.tex"
PRIV = ac.PRIVATE / "compression_detail.csv"

PROF_RANKS = ("Assistant", "Associate", "Professor")
MY_HIRE = 2014
K_RANGE = range(3, 12)
MIN_CELL = 5
LAST = 2025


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


def disclosures() -> dict:
    """{SURNAME: [(given, year, paid), ...]} for every row of every archived disclosure year."""
    out: dict = {}

    def clean(c):
        return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", c))).strip()

    for path in sorted(glob.glob(str(RAW / "salary-disclosure-*_retrieved-*.html"))):
        year = int(re.search(r"salary-disclosure-(\d{4})", path).group(1))
        text = open(path, encoding="utf-8", errors="replace").read()
        for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", text, flags=re.I | re.S):
            cells = [clean(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, flags=re.I | re.S)]
            if len(cells) < 5:
                continue
            try:
                paid = float(cells[3].replace("$", "").replace(",", "").replace(" ", ""))
            except ValueError:
                continue
            out.setdefault(cells[0].upper(), []).append((cells[1].upper(), year, paid))
    return out


def series_for(name_key: str, disc: dict) -> dict:
    """Disclosed pay by year, matched on surname and the first given name (prefix either way)."""
    sur, giv = name_key.split("|", 1)
    g = giv.split()[0] if giv else ""
    out = {}
    for given, year, paid in disc.get(sur, []):
        gg = given.split()[0] if given else ""
        if g and gg and (gg.startswith(g) or g.startswith(gg)):
            if year in out:                       # two matching rows in one year: ambiguous, drop the year
                out[year] = None
            else:
                out[year] = paid
    return {y: p for y, p in out.items() if p is not None}


def spearman(x, y) -> float:
    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
                j += 1
            for t in range(i, j + 1):
                r[order[t]] = (i + j) / 2 + 1
            i = j + 1
        return r
    rx, ry = ranks(x), ranks(y)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = (sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)) ** 0.5
    return num / den if den else float("nan")


def main() -> None:
    params = read(PARAMS)
    check_sources(params)
    f = {r["name"]: float(r["value"]) for r in params if ";" not in r["value"]}
    scale = {t: f[f"scale_{t}"] for t in range(2015, 2027)}
    floor25, t1_25 = f["professor_floor_2025"], f["professorial_t1_2025"]

    rows = read(ac.PRIVATE / "anomaly_inputs.csv")
    me = next(r for r in rows if r["is_subject"] == "1")
    my_pay25 = float(me["salary_2025"])
    disc = disclosures()

    def pay25(r):
        """2025 pay, annualized for 2025 promotees (analysis 4(b)); returns (pay, annualized?)."""
        paid = float(r["salary_2025"])
        if r["rank_2024"] and r["title_rank_2025"] and r["rank_2024"] != r["title_rank_2025"] and r["salary_2024"]:
            a = float(r["salary_2024"]) * 1.036
            return 2 * paid - a, True
        return paid, False

    health = [r for r in rows if r["in_health"] == "1" and r["is_subject"] != "1"
              and r["title_rank_2025"] in PROF_RANKS]
    fallback = [r for r in health if r["hire_year_source"] != "collected"]
    later = [r for r in health if r["hire_year_source"] == "collected" and r["hire_year"] and int(r["hire_year"]) >= 2015]

    # ---- F7(a): inversion now.
    priv = []
    inv = {rk: [0, 0] for rk in PROF_RANKS}       # rank -> [at or above me, total]
    for r in later:
        p, ann = pay25(r)
        inv[r["title_rank_2025"]][1] += 1
        if p >= my_pay25:
            inv[r["title_rank_2025"]][0] += 1
        priv.append(dict(analysis="F7a", name_key=r["name_key"], rank_2025=r["title_rank_2025"], hire_year=r["hire_year"],
                         k="", their_pay=round(p, 2), my_pay=round(my_pay25, 2), above_me=int(p >= my_pay25),
                         note="annualized" if ann else ""))
    inversion = inv["Assistant"][0] + inv["Associate"][0] >= 1

    # ---- F7(b): same career stage.
    hist = read(ac.PRIVATE / "subject_salary_history.csv")
    base = {}
    for h in sorted(hist, key=lambda h: h["effective_date"]):
        if h["effective_date"][5:] == "05-01":
            y = int(h["effective_date"][:4])
            base[y - 1] = base.get(y - 1, float(h["base_before"]))
            base[y] = float(h["base_after"])          # the last 1 May event of the year (reopener included)
    my_disc = series_for(me["name_key"], disc)
    base[2017] = 3 * my_disc[2018] - 2 * base[2018]
    base[2016] = 3 * my_disc[2017] - 2 * base[2017]
    my_paid = {y: base[y - 1] / 3 + 2 * base[y] / 3 for y in range(2017, LAST + 1)}

    def grow(y0, y1):
        g = 1.0
        for s in range(y0 + 1, y1 + 1):
            g *= 1 + scale[s]
        return g

    stage = {k: [0, 0, 0] for k in K_RANGE}       # k -> [above me, compared, of which undisclosed]
    cohort = [r for r in later if 2015 <= int(r["hire_year"]) <= 2022 and r["rank_at_hire"] == "Assistant"]
    unmatched = 0
    for r in cohort:
        ser = series_for(r["name_key"], disc)
        if not ser:
            unmatched += 1
            continue
        hy = int(r["hire_year"])
        for k in K_RANGE:
            y = hy + k
            if y > LAST or (MY_HIRE + k) > LAST:
                continue
            mine = my_paid[MY_HIRE + k] * grow(MY_HIRE + k, y)
            if y in ser:
                theirs, undisclosed = ser[y], False
            elif any(yy > y for yy in ser):
                theirs, undisclosed = None, True      # employed (disclosed later) but under $100,000 that year
            else:
                continue
            above = (theirs is not None) and theirs > mine
            stage[k][1] += 1
            stage[k][0] += int(above)
            stage[k][2] += int(undisclosed)
            priv.append(dict(analysis="F7b", name_key=r["name_key"], rank_2025=r["title_rank_2025"], hire_year=hy, k=k,
                             their_pay="" if theirs is None else round(theirs, 2), my_pay=round(mine, 2),
                             above_me=int(above), note="undisclosed (<100k)" if undisclosed else ""))
    reported = [k for k in K_RANGE if stage[k][1] >= MIN_CELL]
    pooled = [k for k in K_RANGE if 0 < stage[k][1] < MIN_CELL]
    pool = [sum(stage[k][i] for k in pooled) for i in range(3)]
    majority_k = sum(1 for k in reported if stage[k][0] / stage[k][1] > 0.5)
    stage_verdict = bool(reported) and majority_k > len(reported) / 2

    # ---- F8: position within the Professor rank.
    profs = [r for r in health if r["title_rank_2025"] == "Professor"]
    dist = []
    for r in profs:
        p, ann = pay25(r)
        yrs = int(r["years_in_rank"]) if r["years_in_rank"] not in ("", None) else None
        dist.append((p - floor25, yrs, r))
        priv.append(dict(analysis="F8", name_key=r["name_key"], rank_2025="Professor", hire_year=r["hire_year"], k="",
                         their_pay=round(p, 2), my_pay=round(my_pay25, 2), above_me=int(p >= my_pay25),
                         note=f"years_in_rank={yrs}" + ("; annualized" if ann else "")))
    my_dist = my_pay25 - floor25
    all_d = sorted([d for d, _, _ in dist] + [my_dist])
    n_prof = len(all_d)
    below_me = sum(1 for d, _, _ in dist if d < my_dist)
    my_rank = below_me + 1
    q1, q2, q3 = quantiles(all_d, n=4, method="inclusive")
    bottom = my_rank <= 3 or my_rank <= 0.1 * n_prof
    recent = [(d, r) for d, _, r in dist if r["promotion_year"] in ("2024", "2025")]
    recent_n = len(recent) + 1
    recent_below = sum(1 for d, _ in recent if d < my_dist)
    pairs = [(y, d) for d, y, _ in dist if y is not None] + [(int(me["years_in_rank"] or 0), my_dist)]
    rho = spearman([a for a, _ in pairs], [b for _, b in pairs])
    span = t1_25 - floor25

    # ---- Outputs.
    with PRIV.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(priv[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(priv)

    pub = [dict(analysis="F7a", item=f"later_hires_{rk.lower()}", n=inv[rk][1], count=inv[rk][0], value="") for rk in PROF_RANKS]
    pub.append(dict(analysis="F7a", item="fallback_hire_year_not_classified", n=len(fallback), count="", value=""))
    pub.append(dict(analysis="F7a", item="inversion_present", n="", count="", value=inversion))
    for k in reported:
        pub.append(dict(analysis="F7b", item=f"k{k}", n=stage[k][1], count=stage[k][0], value=f"undisclosed={stage[k][2]}"))
    if pooled:
        pub.append(dict(analysis="F7b", item="pooled_k" + "_".join(map(str, pooled)), n=pool[1], count=pool[0],
                        value=f"undisclosed={pool[2]}"))
    pub.append(dict(analysis="F7b", item="verdict_later_hires_paid_more", n=len(cohort), count=unmatched, value=stage_verdict))
    pub.append(dict(analysis="F8", item="professors", n=n_prof, count=my_rank, value=f"q1={q1:.0f};q2={q2:.0f};q3={q3:.0f}"))
    pub.append(dict(analysis="F8", item="at_or_near_bottom", n="", count="", value=bottom))
    with OUT_CSV.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(pub[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(pub)

    t = ["% Generated by scripts/anomaly_compression.py. Do not edit."]
    for k in reported:
        t.append(f"{k} & {stage[k][1]} & {stage[k][0]} & {100 * stage[k][0] / stage[k][1]:.0f}\\% & {stage[k][2]} \\\\")
    if pooled:
        lab = f"{min(pooled)}--{max(pooled)}" if len(pooled) > 1 else str(pooled[0])
        t.append(f"{lab} (pooled) & {pool[1]} & {pool[0]} & "
                 f"{(100 * pool[0] / pool[1]) if pool[1] else 0:.0f}\\% & {pool[2]} \\\\")
    OUT_TAB.write_text("\n".join(t) + "\n", encoding="utf-8")

    m = {"CPLaterAsst": inv["Assistant"][1], "CPLaterAsstAbove": inv["Assistant"][0],
         "CPLaterAssoc": inv["Associate"][1], "CPLaterAssocAbove": inv["Associate"][0],
         "CPLaterProf": inv["Professor"][1], "CPLaterProfAbove": inv["Professor"][0],
         "CPLaterN": len(later), "CPFallback": len(fallback),
         "CPInversion": "present" if inversion else "not present",
         "CPCohortN": len(cohort), "CPUnmatched": unmatched, "CPKReported": len(reported),
         "CPKMajority": majority_k,
         "CPStageVerdict": "are" if stage_verdict else "are not",
         "CPProfN": n_prof, "CPMyRank": my_rank, "CPBelowMe": below_me,
         "CPMyDist": money(my_dist), "CPMyDistPct": f"{100 * my_dist / span:.0f}",
         "CPQOne": money(q1), "CPQTwo": money(q2), "CPQThree": money(q3),
         "CPQOnePct": f"{100 * q1 / span:.0f}", "CPQTwoPct": f"{100 * q2 / span:.0f}", "CPQThreePct": f"{100 * q3 / span:.0f}",
         "CPBottom": "is" if bottom else "is not",
         "CPRecentN": recent_n, "CPRecentBelow": recent_below, "CPRecentReport": int(recent_n >= MIN_CELL),
         "CPRho": f"{rho:.2f}", "CPFloor": money(floor25), "CPTOne": money(t1_25),
         "CPMyPaySeventeen": money(my_paid[2017])}
    lines = ["% Generated by scripts/anomaly_compression.py. Do not edit."]
    lines += [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in m.items()]
    OUT_TEX.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"F7a later hires (collected hire year >= 2015): {len(later)}; fallback not classified: {len(fallback)}")
    for rk in PROF_RANKS:
        print(f"   {rk:10s} at/above me {inv[rk][0]} of {inv[rk][1]}")
    print(f"   inversion present: {inversion}")
    print(f"F7b cohort {len(cohort)} (unmatched {unmatched}); k reported {reported}, pooled {pooled}")
    for k in reported:
        print(f"   k={k}: {stage[k][0]}/{stage[k][1]} above me (undisclosed {stage[k][2]})")
    if pooled:
        print(f"   pooled: {pool[0]}/{pool[1]} (undisclosed {pool[2]})")
    print(f"   verdict later hires paid more: {stage_verdict}")
    print(f"F8 professors {n_prof}; my rank from bottom {my_rank}; my distance {my_dist:.0f} "
          f"({100 * my_dist / span:.0f}% of span); quartiles {q1:.0f}/{q2:.0f}/{q3:.0f}; bottom: {bottom}; "
          f"recent n={recent_n} below me {recent_below}; rho={rho:.2f}")


if __name__ == "__main__":
    main()
