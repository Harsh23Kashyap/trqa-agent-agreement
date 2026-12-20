"""Check a fallback record exported by the site.

Usage: python3 website/tools/check_export.py <record.json> [--data <data.json>]

The record must name the data file it came from (package version and SHA-256 of the data body), cite only claims
that exist, and carry counts that equal both the data file and, when the package is present, the sealed run's
summary. Exit 0 when every check passes, 1 otherwise.
"""
import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
PKG = os.path.dirname(SITE)
SUMMARY = os.path.join(PKG, "results", "extension", "main", "summary.json")


def default_data():
    for rel in ("dist/data.json", "public/data.json"):
        path = os.path.join(SITE, rel)
        if os.path.exists(path):
            return path
    return os.path.join(SITE, "public", "data.json")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("record")
    ap.add_argument("--data", default=default_data())
    a = ap.parse_args()
    problems = []

    with open(a.record) as f:
        rec = json.load(f)
    with open(a.data) as f:
        data = json.load(f)
    body = dict(data)
    digest = body.pop("data_sha256")
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != digest:
        problems.append("the data file does not match its own data_sha256")

    for key in ("schema", "package_version", "data_sha256", "claim_ids", "exported_at", "record"):
        if key not in rec:
            problems.append(f"record lacks {key}")
    if problems:
        return report(problems)
    if rec["schema"] != 1:
        problems.append("schema is not 1")
    if rec["package_version"] != data["package_version"]:
        problems.append("package_version differs from the data file")
    if rec["data_sha256"] != digest:
        problems.append("data_sha256 differs from the data file")

    r = rec["record"]
    score, t = r.get("score"), r.get("threshold")
    if score not in ("agreement", "control") or t not in (0, 1, 2):
        return report(problems + [f"score {score!r} or threshold {t!r} is not one the site offers"])
    entry = next(e for e in data["thresholds"][score] if e["t"] == t)
    for key in ("n", "answered", "correct", "correct_total", "shown", "interval"):
        if r.get(key) != entry[key]:
            problems.append(f"record {key} {r.get(key)!r} differs from the data file {entry[key]!r}")
    claims = {c["id"]: c for c in data["claims"]}
    unknown = [c for c in rec["claim_ids"] if c not in claims]
    if unknown:
        problems.append(f"unknown claim ids {unknown}")
    if rec["claim_ids"] != entry["claims"]:
        problems.append(f"claim ids {rec['claim_ids']} differ from the ones behind this rule {entry['claims']}")
    for value in [v for v in entry["shown"].values() if v] + (entry["interval"] or []):
        if not any(value in claims[c]["display_values"] for c in rec["claim_ids"] if c in claims):
            problems.append(f"{value} is not a display value of the cited claims")

    ledger = {row["k"]: row for row in data["ledger"][score]}
    answered = sum(ledger[k]["total"] for k in ledger if k >= t)
    right = sum(ledger[k]["correct"] for k in ledger if k >= t)
    if (answered, right) != (r["answered"], r["correct"]):
        problems.append("counts do not add up from the ledger rows")
    if r["n"] != sum(row["total"] for row in ledger.values()):
        problems.append("n is not the ledger total")

    if os.path.exists(SUMMARY):
        with open(SUMMARY) as f:
            s = json.load(f)
        key = "agreement_by_label" if score == "agreement" else "control_by_label"
        want_answered = sum(sum(s[key][str(k)]) for k in (0, 1, 2) if k >= t)
        want_right = sum(s[key][str(k)][0] for k in (0, 1, 2) if k >= t)
        if (want_answered, want_right, s["n"], s["correct"]) != (r["answered"], r["correct"], r["n"], r["correct_total"]):
            problems.append("counts differ from the sealed summary")
        checked = "data file and sealed summary"
    else:
        checked = "data file (sealed summary not present)"
    return report(problems, f"{score} threshold {t}: {r['answered']} answered, {r['correct']} correct; checked against the {checked}")


def report(problems, detail=""):
    for p in problems:
        print("FAIL", p)
    print("export check", "FAIL" if problems else "PASS", detail)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
