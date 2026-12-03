#!/usr/bin/env python3
"""Testing the merit explanation: ceiling test and best case for the University.

Pre-registered in docs/rebuttal_prereg.md (analyses 1 and 2). Usage:
  python3 scripts/anomaly_merit_tests.py

Reads:
- data/rebuttal_parameters.csv                 (coefficients, scale increases, SAWG 2024 Tables 5.6-5.8)
- data/raw/documents_manifest.csv              (the source documents' SHA-256 hashes, checked on every run)
- analysis_output/anomaly_subject_results.csv  (my fitted values and gaps, from anomaly_models.R)
- data/private/subject_wg2020.csv              (my own 2014-2020 R scores; private input)

Writes (my own figures only; no colleague data):
- analysis_output/anomaly_merit_tests.csv
- analysis_output/anomaly_merit.tex            (macros)
- analysis_output/anomaly_table_ceiling.tex
- analysis_output/anomaly_table_bestcase.tex
"""

from __future__ import annotations

import csv
import hashlib

import anomaly_common as ac

PARAMS = ac.ROOT / "data" / "rebuttal_parameters.csv"
MANIFEST = ac.ROOT / "data" / "raw" / "documents_manifest.csv"
DOCS = ac.ROOT / "data" / "raw" / "documents"
OUT_CSV = ac.OUT_DIR / "anomaly_merit_tests.csv"
OUT_TEX = ac.OUT_DIR / "anomaly_merit.tex"
OUT_CEIL = ac.OUT_DIR / "anomaly_table_ceiling.tex"
OUT_BEST = ac.OUT_DIR / "anomaly_table_bestcase.tex"

FLAG_ABS, FLAG_REL = 5000.0, 0.90
# Tables 1, 3 and 5 of the November report (pre-registered set).
CEILING_SETS = ("core", "rank", "cs")
MAIN_ROWS = [("S1_main", "Faculty of Health, main"),
             ("S1_x_rank_years", "Faculty of Health, years in rank"),
             ("S1_x_recent", "Faculty of Health, recent-promotion indicator"),
             ("S2_main", "Promotion group, main"),
             ("S2_cs_main", "Promotion group, Mathematics term")]
BEST_ROWS = [("S1_main", "Faculty of Health"),
             ("S1_x_recent", "Faculty of Health, recent-promotion indicator"),
             ("S2_main", "Promotion group")]
COEFS = [("C20", "2020"), ("C2025", "2020 in 2025 dollars"), ("C24", "2024")]


def read(path):
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def money(x: float) -> str:
    return ("$-$" if x < 0 else "") + "\\$" + f"{abs(x):,.0f}".replace(",", "{,}")


def check_sources(params) -> None:
    manifest = {r["document"]: r for r in read(MANIFEST)}
    for doc in sorted({p["source"] for p in params} - {"unit_rating_mean"}):
        m = manifest[doc]
        digest = hashlib.sha256((DOCS / m["file"]).read_bytes()).hexdigest()
        if digest != m["sha256"]:
            raise SystemExit(f"{doc}: archived file does not match its SHA-256")


def flagged(pred: float, actual: float) -> bool:
    return pred - actual > FLAG_ABS and actual < FLAG_REL * pred


def main() -> None:
    params = read(PARAMS)
    check_sources(params)
    p = {r["name"]: r["value"] for r in params}
    f = {k: float(v) for k, v in p.items() if ";" not in v}

    subj = read(ac.PRIVATE / "subject_wg2020.csv")[0]
    scores = [float(x) for x in subj["r_scores_2014_2020"].split(";")]
    r_me = sum(scores) / len(scores)
    alt = next(r for r in read(ac.PRIVATE / "subject_wg2020.csv") if "5 evaluations" in r["scenario"])
    alt_scores = [float(x) for x in alt["r_scores_2014_2020"].split(";")]
    r_me_alt = sum(alt_scores) / len(alt_scores)
    my_opas = int(subj["opa_count_2020"])

    factor = 1.0
    for y in range(2021, 2026):
        factor *= 1 + f[f"scale_{y}"]
    factor_incl_2020 = factor * (1 + f["scale_2020"])
    coef = {"C20": (f["r_coef_2020"], f["opa_coef_2020"]),
            "C2025": (f["r_coef_2020"] * factor, f["opa_coef_2020"] * factor),
            "C24": (f["r_coef_2024"], f["opa_coef_2024"])}
    cap, soft = f["r_cap"], f["r_max_any"]

    res = {r["spec"]: r for r in read(ac.OUT_DIR / "anomaly_subject_results.csv")}
    rows, ceil = [], {}
    specs = [s for s, r in res.items() if r["set"] in CEILING_SETS]
    for s in specs:
        gap = float(res[s]["gap"])
        for c, _ in COEFS:
            rc = coef[c][0]
            be = gap / rc
            mx = rc * (cap - r_me)
            ceil[(s, c)] = dict(gap=gap, breakeven=be, required=r_me + be, max_explained=mx,
                                leftover=max(0.0, gap - mx))
            rows.append(dict(analysis="ceiling", spec=s, table=res[s]["set"], coefficient=c, peer_r="",
                             peer_opas="", gap=round(gap, 2), breakeven_r=round(be, 4),
                             required_peer_r=round(r_me + be, 4), max_explained=round(mx, 2),
                             leftover=round(max(0.0, gap - mx), 2), adjustment="", adjusted_prediction="",
                             ratio="", flagged=""))

    # Analysis 2: every prediction below uses my 2025 rank, Professor.
    dist = [float(x) for x in p["opa_dist_professor"].split(";")]
    peer_opas = sum(k * q for k, q in enumerate(dist))
    dist_a = [float(x) for x in p["opa_dist_associate"].split(";")]
    peer_opas_assoc = sum(k * q for k, q in enumerate(dist_a))
    best = {}
    for s, _ in BEST_ROWS:
        fitted, actual = float(res[s]["fitted"]), float(res[s]["actual"])
        for c, _ in COEFS:
            rc, oc = coef[c]
            for label, peer_r in (("rank", f["r_health_professor"]), ("unit", f["r_unit_target"])):
                adj = rc * (peer_r - r_me) + oc * (peer_opas - my_opas)
                pred = fitted - adj
                best[(s, c, label)] = dict(adj=adj, pred=pred, ratio=actual / pred, gap=pred - actual,
                                           flag=flagged(pred, actual))
                rows.append(dict(analysis="bestcase_" + label, spec=s, table="", coefficient=c, peer_r=peer_r,
                                 peer_opas=round(peer_opas, 4), gap=round(pred - actual, 2), breakeven_r="",
                                 required_peer_r="", max_explained="", leftover="", adjustment=round(adj, 2),
                                 adjusted_prediction=round(pred, 2), ratio=round(actual / pred, 6),
                                 flagged=flagged(pred, actual)))

    with OUT_CSV.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    # Ceiling table.
    t = ["% Generated by scripts/anomaly_merit_tests.py. Do not edit.",
         "\\textit{Most merit can explain (every peer at 2.0)} & & " +
         " & ".join("" for _ in COEFS) + " & " + " & ".join(money(coef[c][0] * (cap - r_me)) for c, _ in COEFS) + " \\\\",
         "\\midrule"]
    for s, label in MAIN_ROWS:
        v = [ceil[(s, c)] for c, _ in COEFS]
        t.append(f"{label} & {money(v[0]['gap'])} & " + " & ".join(f"{x['required']:.2f}" for x in v) + " & " +
                 " & ".join(money(x["leftover"]) for x in v) + " \\\\")
    smallest = min(specs, key=lambda s: float(res[s]["gap"]))
    v = [ceil[(smallest, c)] for c, _ in COEFS]
    t.append(f"Smallest gap of all {len(specs)} & {money(v[0]['gap'])} & " +
             " & ".join(f"{x['required']:.2f}" for x in v) + " & " + " & ".join(money(x["leftover"]) for x in v) + " \\\\")
    t.append("\\midrule")
    above = {c: sum(ceil[(s, c)]["required"] > cap for s in specs) for c, _ in COEFS}
    above_soft = {c: sum(ceil[(s, c)]["required"] > soft for s in specs) for c, _ in COEFS}
    t.append(f"Specifications above 2.0 (of {len(specs)}) & & " + " & ".join(str(above[c]) for c, _ in COEFS) +
             " & & & \\\\")
    t.append(f"Specifications above {soft:.2f} (of {len(specs)}) & & " +
             " & ".join(str(above_soft[c]) for c, _ in COEFS) + " & & & \\\\")
    OUT_CEIL.write_text("\n".join(t) + "\n", encoding="utf-8")

    # Best-case table.
    yn = lambda b: "Yes" if b else "No"
    b = ["% Generated by scripts/anomaly_merit_tests.py. Do not edit."]
    for i, (s, label) in enumerate(BEST_ROWS):
        b.append(f"\\multicolumn{{8}}{{l}}{{\\textit{{{label}: predicted {money(float(res[s]['fitted']))}, "
                 f"actual {money(float(res[s]['actual']))}}}}} \\\\")
        for c, clab in COEFS:
            r1, r2 = best[(s, c, "rank")], best[(s, c, "unit")]
            b.append(f"\\quad {clab} & {money(r1['adj'])} & {money(r1['pred'])} & {100 * r1['ratio']:.1f}\\% & "
                     f"{yn(r1['flag'])} & {money(r2['adj'])} & {100 * r2['ratio']:.1f}\\% & {yn(r2['flag'])} \\\\")
        if i < len(BEST_ROWS) - 1:
            b.append("\\midrule")
    OUT_BEST.write_text("\n".join(b) + "\n", encoding="utf-8")

    # Macros.
    m = {"MTRMe": f"{r_me:.2f}", "MTRMeAlt": f"{r_me_alt:.2f}", "MTCap": f"{cap:.1f}", "MTSoft": f"{soft:.2f}",
         "MTScaleFactor": f"{factor:.4f}", "MTScalePct": f"{100 * (factor - 1):.1f}",
         "MTScalePctIncl": f"{100 * (factor_incl_2020 - 1):.1f}",
         "MTNSpecs": len(specs), "MTPeerOPA": f"{peer_opas:.2f}", "MTPeerOPAAssoc": f"{peer_opas_assoc:.2f}",
         "MTHealthOPA": f"{f['opa_health_mean']:.2f}", "MTPeerRProf": f"{f['r_health_professor']:.2f}",
         "MTPeerRAssoc": f"{f['r_health_associate']:.2f}", "MTUnitR": f"{f['r_unit_target']:.2f}",
         "MTRCoefTwentyFour": money(f["r_coef_2024"]), "MTOPACoefTwentyFour": money(f["opa_coef_2024"]),
         "MTOPACoefTwenty": money(f["opa_coef_2020"]),
         "MTRCoefSixteen": money(f["r_coef_2016"]), "MTSmallestSpec": ("Faculty of Health" if res[smallest]["stage"] == "1" else "promotion group") + ", " +
                           res[smallest]["label"].replace("%", "\\%")}
    names = {"C20": "Twenty", "C2025": "Scaled", "C24": "TwentyFour"}
    for c, _ in COEFS:
        n = names[c]
        m[f"MTRCoef{n}"] = money(coef[c][0])
        m[f"MTMax{n}"] = money(coef[c][0] * (cap - r_me))
        m[f"MTAbove{n}"] = above[c]
        m[f"MTAboveSoft{n}"] = above_soft[c]
        for s, key in (("S1_main", "One"), ("S2_main", "Two"), ("S1_x_recent", "Recent")):
            x = ceil[(s, c)]
            m[f"MTReq{key}{n}"] = f"{x['required']:.2f}"
            m[f"MTLeft{key}{n}"] = money(x["leftover"])
        x = ceil[(smallest, c)]
        m[f"MTReqSmallest{n}"] = f"{x['required']:.2f}"
        for s, key in (("S1_main", "One"), ("S2_main", "Two"), ("S1_x_recent", "Recent")):
            for lab, lk in (("rank", "Rank"), ("unit", "Unit")):
                y = best[(s, c, lab)]
                m[f"MTBest{key}{n}{lk}Adj"] = money(y["adj"])
                m[f"MTBest{key}{n}{lk}Pred"] = money(y["pred"])
                m[f"MTBest{key}{n}{lk}Ratio"] = f"{100 * y['ratio']:.1f}"
                m[f"MTBest{key}{n}{lk}Flag"] = yn(y["flag"])
    m["MTBestFlagN"] = sum(v["flag"] for v in best.values())
    m["MTBestN"] = len(best)
    m["MTBestRankFlagN"] = sum(v["flag"] for k, v in best.items() if k[2] == "rank")
    m["MTBestRankN"] = sum(1 for k in best if k[2] == "rank")
    rk = [v["ratio"] for k, v in best.items() if k[2] == "rank"]
    m["MTBestRankRatioRange"] = f"{100 * min(rk):.1f} to {100 * max(rk):.1f}"
    for s_, key in (("S1_main", "One"), ("S2_main", "Two"), ("S1_x_recent", "Recent")):
        req = [ceil[(s_, c)]["required"] for c, _ in COEFS]
        left = [ceil[(s_, c)]["leftover"] for c, _ in COEFS]
        m[f"MTReq{key}Range"] = f"{min(req):.2f} to {max(req):.2f}"
        m[f"MTLeft{key}Range"] = f"{money(min(left))} to {money(max(left))}"
        for lab, lk in (("rank", "Rank"), ("unit", "Unit")):
            v = [best[(s_, c, lab)] for c, _ in COEFS]
            m[f"MTBest{key}{lk}FlagN"] = sum(x["flag"] for x in v)
            m[f"MTBest{key}{lk}Range"] = f"{100 * min(x['ratio'] for x in v):.1f} to {100 * max(x['ratio'] for x in v):.1f}"
            m[f"MTBest{key}{lk}AdjRange"] = f"{money(min(x['adj'] for x in v))} to {money(max(x['adj'] for x in v))}"
    mx = [coef[c][0] * (cap - r_me) for c, _ in COEFS]
    m["MTMaxRange"] = f"{money(min(mx))} to {money(max(mx))}"
    m["MTAboveRange"] = f"{min(above.values())} to {max(above.values())}"
    sm = [ceil[(smallest, c)]["required"] for c, _ in COEFS]
    m["MTReqSmallestRange"] = f"{min(sm):.2f} to {max(sm):.2f}"
    m["MTSmallestGap"] = money(float(res[smallest]["gap"]))
    m["MTSmallestMaxGap"] = money(max(float(res[s]["gap"]) for s in specs))
    lines = ["% Generated by scripts/anomaly_merit_tests.py. Do not edit."]
    lines += [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in m.items()]
    OUT_TEX.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Ceiling: {len(specs)} specifications; above 2.0: {above}; above {soft}: {above_soft}")
    print(f"Best case flagged: {m['MTBestFlagN']} of {m['MTBestN']}")


if __name__ == "__main__":
    main()
