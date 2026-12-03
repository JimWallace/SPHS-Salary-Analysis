#!/usr/bin/env python3
"""Independent checks on the anomaly screen outputs.

Usage:
  python3 scripts/anomaly_check.py

1. Hand check: recomputes the subject's fitted salary in every specification as the sum of
   (model-matrix value x coefficient) from analysis_output/anomaly_subject_design.csv, and compares it
   with analysis_output/anomaly_subject_results.csv.
2. Independent refit: rebuilds the design matrix for the two main specifications in Python (own
   factor coding, numpy least squares) on the same people (data/private/anomaly_model_samples.csv) and
   compares the subject's prediction and the adjusted R^2 with R's.
3. Name audit: no colleague's name may appear in any public output (analysis_output/, output/,
   docs/, the report source and its PDF text). Prints file and line only, never the name. The Computer
   Science listing names (data/private/cs_roster.csv) are checked too.
4. Row-level audit: no pseudonymous person id (P + 8 hex digits) in any public output, and the public
   screen-rate file has one row per specification (totals only).

Exits non-zero if any check fails.
"""

from __future__ import annotations

import csv
import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

import anomaly_common as ac
import promotion_cohort as pc

ROOT = ac.ROOT
OUT = ac.OUT_DIR
TOL = 1.0  # dollars


def read(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def hand_check() -> list[str]:
    errors = []
    design = read(OUT / "anomaly_subject_design.csv")
    results = {r["spec"]: float(r["fitted"]) for r in read(OUT / "anomaly_subject_results.csv")}
    for spec, fitted in results.items():
        rows = [r for r in design if r["spec"] == spec]
        total = sum(float(r["x"]) * float(r["coef"]) for r in rows if r["coef"] not in ("", "NA"))
        status = "ok" if abs(total - fitted) <= TOL else "MISMATCH"
        print(f"  hand check {spec:22s} R {fitted:12,.2f}  sum(x*b) {total:12,.2f}  {status}")
        if status != "ok":
            errors.append(f"hand check {spec}")
    return errors


def dummies(values: list[str], ref: str) -> tuple[list[str], np.ndarray]:
    levels = sorted(set(values) - {ref})
    return levels, np.array([[1.0 if v == lev else 0.0 for lev in levels] for v in values]).reshape(len(values), -1)


def refit(spec: str, stage: int, screen: bool = True) -> list[str]:
    inputs = {r["person_id"]: r for r in read(ac.PRIVATE / "anomaly_inputs.csv")}
    sample = [r for r in read(ac.PRIVATE / "anomaly_model_samples.csv") if r["spec"] == spec]
    subject = next(r for r in inputs.values() if r["is_subject"] == "1")
    people = [inputs[r["person_id"]] for r in sample] + [subject]
    y = np.array([float(r["salary"]) for r in sample])
    yrs = np.array([2025 - int(p["hire_year"]) for p in people], dtype=float)
    lag = np.array([float(p["lag"]) for p in people])
    cols = [np.ones(len(people)), lag, yrs, yrs ** 2]
    if stage == 1:
        cats = [("highest_degree", "Doctoral"), ("current_rank", "Assistant"), ("rank_at_hire", "Assistant")]
    else:
        groups = [p["academic_group_s2"] for p in people]
        counts = {g: groups[:-1].count(g) for g in set(groups)}
        for p in people:
            if counts.get(p["academic_group_s2"], 0) < 3 and p["academic_group_s2"] != "Health":
                p["academic_group_s2"] = "Other"
        cats = [("academic_group_s2", "Health")]
    for field, ref in cats:
        values = [p[field] for p in people]
        present = set(values[:-1])
        ref = ref if ref in present else max(present, key=values[:-1].count)
        _, m = dummies(values, ref)
        if m.size:
            cols.append(m)
    X = np.column_stack(cols)
    # Lag x rank-at-hire, if R kept it: R's coefficient names say so.
    coef_terms = {r["term"] for r in read(OUT / "anomaly_coefficients.csv") if r["spec"] == spec}
    if any(t.startswith("lag:rank_at_hire") for t in coef_terms):
        values = [p["rank_at_hire"] for p in people]
        _, m = dummies(values, "Assistant")
        X = np.column_stack([X, m * lag[:, None]])
    Xo, xs = X[:-1], X[-1]
    keep = np.linalg.matrix_rank(Xo) == Xo.shape[1]
    b, *_ = np.linalg.lstsq(Xo, y, rcond=None)
    pred = float(xs @ b)
    resid = y - Xo @ b
    n, k = Xo.shape
    rank = np.linalg.matrix_rank(Xo)
    r2 = 1 - resid @ resid / ((y - y.mean()) @ (y - y.mean()))
    adj = 1 - (1 - r2) * (n - 1) / (n - rank)
    r_res = next(r for r in read(OUT / "anomaly_subject_results.csv") if r["spec"] == spec)
    r_fit = next(r for r in read(OUT / "anomaly_fit_summary.csv") if r["spec"] == spec)
    ok = abs(pred - float(r_res["fitted"])) <= TOL and abs(adj - float(r_fit["adj_r2"])) < 1e-6
    print(f"  refit {spec:10s} numpy {pred:12,.2f} vs R {float(r_res['fitted']):12,.2f}; adj R2 {adj:.6f} vs "
          f"{float(r_fit['adj_r2']):.6f}; full rank {keep}  {'ok' if ok else 'MISMATCH'}")
    errors = [] if ok else [f"refit {spec}"]
    if stage == 1 and screen:
        errors += screen_check(spec, Xo, y)
    return errors


def screen_check(spec: str, X: np.ndarray, y: np.ndarray) -> list[str]:
    """The screen for every colleague by brute force: drop each colleague, refit, predict them, apply the
    two-part rule. Compares the count with the public total (no row-level output)."""
    flagged, not_est = 0, 0
    for i in range(len(y)):
        keep = np.arange(len(y)) != i
        Xi = X[keep]
        if np.linalg.matrix_rank(Xi) < np.linalg.matrix_rank(X):
            not_est += 1  # the only member of a category: no leave-one-out prediction
            continue
        b, *_ = np.linalg.lstsq(Xi, y[keep], rcond=None)
        fitted = float(X[i] @ b)
        flagged += (fitted - y[i] > 5000) and (y[i] < 0.9 * fitted)
    pub = next(r for r in read(OUT / "anomaly_screen_rates.csv") if r["spec"] == spec)
    ok = flagged == int(pub["n_flagged"]) and len(y) - not_est == int(pub["n_estimable"])
    print(f"  screen {spec:9s} brute-force refits: {flagged} flagged of {len(y) - not_est} vs R "
          f"{pub['n_flagged']} of {pub['n_estimable']}  {'ok' if ok else 'MISMATCH'}")
    return [] if ok else [f"screen {spec}"]


def public_files() -> list[Path]:
    files = [p for d in ("analysis_output", "output", "docs") for p in (ROOT / d).glob("**/*")
             if p.is_file() and ("anomaly" in p.name or "rebuttal" in p.name)]
    return files + [ROOT / "anomaly_report.tex"]


def row_audit() -> list[str]:
    hits = 0
    for f in public_files():
        if not f.exists():
            continue
        for i, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if re.search(r"\bP[0-9a-f]{8}\b", line.replace("P1234abcd", "")):  # the protocol's example id
                print(f"  PERSON ID {f.relative_to(ROOT)}:{i}")
                hits += 1
    rates = read(OUT / "anomaly_screen_rates.csv")
    specs = [r["spec"] for r in rates]
    ok = len(specs) == len(set(specs)) and not {"person_id", "actual", "loo_fitted"} & set(rates[0])
    print(f"  row-level audit: {hits} person ids in public outputs; screen rates one row per spec: {ok}")
    return [] if hits == 0 and ok else ["row-level audit"]


def name_audit() -> list[str]:
    """Full names ("Given Surname", "Surname, Given") and distinctive surnames of everyone in the inputs
    and the Health roster, other than the subject."""
    people = read(ac.PRIVATE / "anomaly_inputs.csv")
    targets = {r["person_id"]: r for r in read(ac.PRIVATE / "anomaly_targets.csv")}
    roster = read(ac.PRIVATE / "health_roster.csv")
    names: set[str] = set()
    surnames: set[str] = set()
    for p in people:
        if p["is_subject"] == "1":
            continue
        t = targets[p["person_id"]]
        sur, giv = t["disc_surname"].title(), t["disc_given"].split()[0].title()
        names |= {f"{giv} {sur}", f"{sur}, {giv}"}
        for s in t["disc_surname"].split():
            if len(s) >= 6:
                surnames.add(s.title())
        names.add(t["display_name"])
    for r in roster:
        names.add(r["name"])
    cs_roster = ac.PRIVATE / "cs_roster.csv"
    if cs_roster.exists():
        for r in read(cs_roster):
            names.add(r["name"])
            toks = r["name"].split()
            if toks and len(toks[-1]) >= 6:
                surnames.add(toks[-1])
    surnames -= {"Wallace"}
    # Follow-up analyses: every comparator's surname is audited, whatever its length. The two same-day
    # comparators appear in public outputs only as "Comparator A/B"; the named copy is built privately.
    comp = ac.PRIVATE / "followup_comparators.csv"
    if comp.exists():
        for r in read(comp):
            surnames.add(r["surname"].title())
            names |= {f"{r['given'].title()} {r['surname'].title()}", f"{r['surname'].title()}, {r['given'].title()}"}
    files = public_files()
    pdf = ROOT / "anomaly_report.pdf"
    texts = []
    for f in files:
        if f.exists():
            texts.append((f, f.read_text(encoding="utf-8", errors="replace")))
    if pdf.exists():
        texts.append((pdf, subprocess.run(["pdftotext", str(pdf), "-"], capture_output=True, text=True).stdout))
    hits = 0
    for f, text in texts:
        for i, line in enumerate(text.splitlines(), 1):
            for n in names:
                if n and n in line:
                    print(f"  NAME HIT (full name) {f.relative_to(ROOT)}:{i}")
                    hits += 1
            for s in surnames:
                if re.search(rf"\b{re.escape(s)}\b", line):
                    print(f"  NAME HIT (surname) {f.relative_to(ROOT)}:{i}")
                    hits += 1
    print(f"  name audit: {len(texts)} files, {len(names)} names and {len(surnames)} surnames checked, {hits} hits")
    return ["name audit"] if hits else []


def halfyear_check() -> list[str]:
    """Pre-registered analysis 4: independent refits, and the drop/annualize rules re-derived from the inputs."""
    errors = []
    for spec, stage in (("S1_hy_main_drop", 1), ("S1_hy_main_ann", 1), ("S2_hy_main_drop", 2), ("S2_hy_main_ann", 2)):
        errors += refit(spec, stage, screen=False)
    inputs = {r["person_id"]: r for r in read(ac.PRIVATE / "anomaly_inputs.csv")}
    promo = {k for k, r in inputs.items() if r["is_subject"] != "1" and r["promotion_year"] == "2025"
             and r["promotion_year_source"] == "exact"}
    samples = read(ac.PRIVATE / "anomaly_model_samples.csv")
    bad = 0
    for spec in ("S1_hy_main_drop", "S1_hy_recent_drop", "S2_hy_main_drop"):
        bad += sum(r["person_id"] in promo for r in samples if r["spec"] == spec)
    n_ann = 0
    for spec in ("S1_hy_main_ann", "S1_hy_recent_ann", "S2_hy_main_ann"):
        for r in samples:
            if r["spec"] != spec or r["person_id"] not in promo:
                continue
            i = inputs[r["person_id"]]
            want = 2 * float(i["salary_2025"]) - float(i["salary_2024"]) * 1.036 if i["salary_2024"] else float(i["salary_2025"])
            n_ann += 1
            bad += abs(float(r["salary"]) - want) > TOL
    print(f"  half-year rules: {n_ann} annualized rows re-derived; violations {bad}")
    return errors + (["half-year rules"] if bad else [])


def merit_check() -> list[str]:
    """Pre-registered analyses 1 and 2, recomputed by hand for the main Faculty of Health fit."""
    rows = read(OUT / "anomaly_merit_tests.csv")
    res = {r["spec"]: r for r in read(OUT / "anomaly_subject_results.csv")}
    gap, fitted, actual = (float(res["S1_main"][k]) for k in ("gap", "fitted", "actual"))
    r_me = (1.25 + 6 * 1.5) / 7
    scale = 1.01 * 1.03 * 1.02 * 1.047 * 1.036
    want = {"C20": 27711.54, "C2025": 27711.54 * scale, "C24": 24822.0}
    opa = {"C20": 3881.91, "C2025": 3881.91 * scale, "C24": 3953.0}
    peer_opa = 0.19 + 2 * 0.20 + 3 * 0.15 + 4 * 0.10 + 5 * 0.04
    errors = []
    for c, rc in want.items():
        ceil = next(r for r in rows if r["analysis"] == "ceiling" and r["spec"] == "S1_main" and r["coefficient"] == c)
        best = next(r for r in rows if r["analysis"] == "bestcase_rank" and r["spec"] == "S1_main" and r["coefficient"] == c)
        req = r_me + gap / rc
        pred = fitted - rc * (1.70 - r_me) - opa[c] * peer_opa
        ok = abs(req - float(ceil["required_peer_r"])) < 1e-3 and abs(pred - float(best["adjusted_prediction"])) <= TOL
        flag = pred - actual > 5000 and actual < 0.9 * pred
        ok = ok and str(flag) == best["flagged"]
        print(f"  merit {c:6s} required peer R {req:.4f}; best-case prediction {pred:12,.2f}  {'ok' if ok else 'MISMATCH'}")
        if not ok:
            errors.append(f"merit {c}")
    tables = ac.ROOT / "data" / "raw" / "documents" / "salary-anomaly-working-group-2024_retrieved-2026-12-03.pdf"
    try:
        text = subprocess.run(["pdftotext", "-layout", str(tables), "-"], capture_output=True, text=True,
                              check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        print("  SAWG 2024 table values: pdftotext not available, skipped")
        return errors
    need = [r"Professor\s+1\.7\s+1\.76", r"Associate Professor\s+1\.58", r"Average Rs 2014-20\s+24822",
            r"Number of OPAs\s+3953", r"\n2\s+0\.01\s+0\.10\s+0\.05\s+0\.20"]
    missing = [n for n in need if not re.search(n, text)]
    print(f"  SAWG 2024 table values found in the archived PDF: {len(need) - len(missing)} of {len(need)}")
    return errors + (["SAWG 2024 values"] if missing else [])


def replay_check() -> list[str]:
    """Pre-registered analysis 3, recomputed in closed form from hand-entered public values."""
    scale = {2015: .0195, 2016: .0195, 2017: .015, 2018: .02, 2019: .0215, 2020: .0215, 2021: .01, 2022: .03,
             2023: .02, 2024: .047, 2025: .036}
    siu = {2015: 3714, 2016: 3786, 2017: 3843, 2018: 3920, 2019: 4004, 2020: 4090, 2021: 4131, 2022: 4172,
           2023: 4214, 2024: 4538, 2025: 4701}
    k_pub = (0.25 + 0.25 * 0.98 + 0.5 * 0.73) / (1.61 - 0.75 * 0.25 - 1.25 * 0.02)
    paid = {**scale, 2022: .01, 2023: .01}
    hist = [h for h in read(ac.PRIVATE / "subject_salary_history.csv") if h["reason"] == "Annual Salary Increase"]
    v = {t: siu[t] * k_pub for t in siu}
    for h in hist:
        t = int(h["effective_date"][:4])
        if t in siu:
            v[t] = (float(h["base_after"]) - float(h["base_before"]) * (1 + paid[t])) / 1.5
    grow = lambda t: math.prod(1 + scale[s] for s in range(t + 1, 2026))
    pro = {t: (4 / 12 if t == 2015 else 1.0) for t in siu}
    r_old = {t: (1.25 if t == 2015 else 1.5) for t in siu}
    b = sum((1.60 - r_old[t]) * pro[t] * v[t] * grow(t) for t in siu)
    d = 0.57 * siu[2021] * grow(2021)
    base = 87000.0
    for t in sorted(siu):
        base = base * (1 + scale[t]) + 1.5 * k_pub * siu[t] * (pro[t] if t > 2015 else 1.25 / 1.5 * pro[t])
    val = (base - 162628.83) / 162628.83
    rows = {r["key"]: r for r in read(OUT / "anomaly_replay.csv") if r["kind"] == "claim"}
    path = {r["key"]: r for r in read(OUT / "anomaly_replay.csv") if r["kind"] == "path"}
    got_val = (float(path["2025"]["replay_public"]) - 162628.83) / 162628.83
    checks = [("(b) 2025", b, float(rows["b"]["diff2025"])), ("(d) 2025", d, float(rows["d"]["diff2025"])),
              ("(a) 2025", 0.0, float(rows["a"]["diff2025"])), ("validation %", 100 * val, 100 * got_val)]
    errors = []
    for name, want, got in checks:
        ok = abs(want - got) < 1.0
        print(f"  replay {name:13s} closed form {want:12,.2f} vs script {got:12,.2f}  {'ok' if ok else 'MISMATCH'}")
        if not ok:
            errors.append(f"replay {name}")
    ocr = (ac.ROOT / "data" / "raw" / "documents" / "salary-settlement-2015-2018_ocr.txt").read_text(encoding="utf-8")
    found = all(re.search(p, ocr) for p in (r"May 1,\s*2015\s+1\.95%", r"May 1,\s*2016\s+1\.95%", r"May 1,\s*2017\s+1\.50%"))
    print(f"  2015-2018 scale increases found in the archived OCR text: {'yes' if found else 'NO'}")
    return errors + ([] if found else ["2015-2018 scale"])


def followup_check() -> list[str]:
    """Follow-up analyses F1 and F5, recomputed in closed form from hand-entered public values and my records."""
    scale = {2015: .0195, 2016: .0195, 2017: .015, 2018: .02, 2019: .0215, 2020: .0215, 2021: .01, 2022: .03,
             2023: .02, 2024: .047, 2025: .036}
    siu = {2015: 3714, 2016: 3786, 2017: 3843, 2018: 3920, 2019: 4004, 2020: 4090, 2021: 4131, 2022: 4172,
           2023: 4214, 2024: 4538, 2025: 4701}
    k_pub = (0.25 + 0.25 * 0.98 + 0.5 * 0.73) / (1.61 - 0.75 * 0.25 - 1.25 * 0.02)
    paid = {**scale, 2022: .01, 2023: .01}
    hist = [h for h in read(ac.PRIVATE / "subject_salary_history.csv") if h["reason"] == "Annual Salary Increase"]
    v = {t: siu[t] * k_pub for t in siu}
    for h in hist:
        t = int(h["effective_date"][:4])
        if t in siu:
            v[t] = (float(h["base_after"]) - float(h["base_before"]) * (1 + paid[t])) / 1.5
    grow = lambda t: math.prod(1 + scale[s] for s in range(t + 1, 2026))
    pro = {t: (4 / 12 if t == 2015 else 1.0) for t in siu}
    b1 = sum(0.25 * pro[t] * v[t] * grow(t) for t in siu)          # every rating one step (0.25) higher
    b3 = 0.10 * v[2025]                                             # overall 1.50 -> 1.60 for 1 May 2025
    b17 = 3 * 108454.96 - 2 * 110629.20                             # my 2018 disclosure and 1 May 2018 base
    b16 = 3 * 101118.60 - 2 * b17                                   # my 2017 disclosure
    excess = b17 - b16 * (1 + scale[2017]) - 1.5 * k_pub * siu[2017]
    rows = {r["item"]: r for r in read(OUT / "anomaly_followup.csv")}
    checks = [("(b1) 2025", b1, float(rows["b1:none:main"]["value_2025"])),
              ("(b3) 2025", b3, float(rows["b3:none:main"]["value_2025"])),
              ("2017 excess", excess, float(rows["excess_2017"]["value_2025"]))]
    errors = []
    for name, want, got in checks:
        ok = abs(want - got) < 1.0
        print(f"  follow-up {name:12s} closed form {want:12,.2f} vs script {got:12,.2f}  {'ok' if ok else 'MISMATCH'}")
        if not ok:
            errors.append(f"follow-up {name}")
    return errors


def compression_check() -> list[str]:
    """F7-F8: my distance above the 2025 Professor floor, and the public outputs carry no person keys."""
    errors = []
    my = 162628.83 - 154147
    rows = read(OUT / "anomaly_compression.csv")
    tex = (OUT / "anomaly_compression.tex").read_text(encoding="utf-8")
    ok = "\\newcommand{\\CPMyDist}{\\$8{,}482}" in tex
    print(f"  F8 distance above floor: closed form {my:,.2f}; macro {'ok' if ok else 'MISMATCH'}")
    if not ok:
        errors.append("F8 distance")
    leak = any("|" in v for r in rows for v in r.values() if v)
    print(f"  F7-F8 public rows carry person keys: {leak}")
    if leak:
        errors.append("F7-F8 person keys")
    return errors


def main() -> None:
    errors = []
    print("1. Hand check of the subject's fitted values")
    errors += hand_check()
    print("2. Independent refit (numpy)")
    errors += refit("S1_main", 1) + refit("S2_main", 2)
    if any(r["spec"] == "C1_main" for r in read(OUT / "anomaly_subject_results.csv")):
        errors += refit("C1_main", 1, screen=False)
    print("2b. Half-year promotion pay (pre-registered analysis 4)")
    errors += halfyear_check()
    print("2c. Merit tests (pre-registered analyses 1 and 2)")
    errors += merit_check()
    print("2d. Salary replay (pre-registered analysis 3)")
    errors += replay_check()
    print("2e. Follow-up analyses F1 and F5")
    errors += followup_check()
    print("2f. Compression and position in rank (F7-F8)")
    errors += compression_check()
    print("3. Name audit of public outputs")
    errors += name_audit()
    print("4. Row-level audit of public outputs")
    errors += row_audit()
    if errors:
        sys.exit("FAILED: " + ", ".join(errors))
    print("All checks passed.")


if __name__ == "__main__":
    main()
