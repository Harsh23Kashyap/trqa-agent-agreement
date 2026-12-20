"""Compare every field in dist/data.json back to claims.json and results/, and every number the built page tags
with a claim id back to that claim's display values. Exit 1 on any difference."""
import hashlib
import html
import json
import os
import re
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DIST = os.path.join(os.path.dirname(__file__), "..", "dist")
NUMBER = re.compile(r"(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?")


def load(rel):
    with open(os.path.join(PKG, rel)) as f:
        return json.load(f)


def main():
    problems = []
    data = json.load(open(os.path.join(DIST, "data.json")))
    claims = {c["id"]: c for c in load("claims.json")["claims"]}
    s = load("results/extension/main/summary.json")
    wiki1 = load("results/baseline/wiki1-rescore.json")
    val = load("results/main-independent-validation.json")

    body = dict(data)
    digest = body.pop("data_sha256")
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != digest:
        problems.append("data_sha256 does not match the data body")

    seen = set()
    for c in data["claims"]:
        src = claims.get(c["id"])
        seen.add(c["id"])
        if not src:
            problems.append(f"claim {c['id']} not in claims.json")
            continue
        for key in ("text", "label", "display_values", "evidence"):
            if src[key] != c[key]:
                problems.append(f"claim {c['id']} {key} differs from claims.json")
    if seen != set(claims):
        problems.append(f"claims missing from data.json: {sorted(set(claims) - seen)}")

    if (data["study"]["n"], data["study"]["correct"]) != (s["n"], s["correct"]):
        problems.append("study n or correct differs from summary.json")

    for score, key in (("agreement", "agreement_by_label"), ("control", "control_by_label")):
        for row in data["ledger"][score]:
            right, wrong = s[key][str(row["k"])]
            if (row["correct"], row["total"]) != (right, right + wrong):
                problems.append(f"ledger {score} k={row['k']} differs from summary.json")
        for entry in data["thresholds"][score]:
            levels = [k for k in (0, 1, 2) if k >= entry["t"]]
            answered = sum(sum(s[key][str(k)]) for k in levels)
            right = sum(s[key][str(k)][0] for k in levels)
            if (entry["answered"], entry["correct"]) != (answered, right):
                problems.append(f"threshold {score} t={entry['t']} differs from summary.json")
            for shown in [v for v in entry["shown"].values() if v] + (entry["interval"] or []):
                if not any(shown in claims[cid]["display_values"] for cid in entry["claims"]):
                    problems.append(f"threshold {score} t={entry['t']} shows {shown}, not a display value of {entry['claims']}")

    for name, key, ci_key in (("agreement", "auroc_agreement", "auroc_agreement_ci95"), ("control", "auroc_control", "auroc_control_ci95"),
                              ("diff", "auroc_diff", "auroc_diff_ci95")):
        a = data["auroc"][name]
        want = [f"{s[key]:.3f}", f"{s[ci_key][0]:.3f}", f"{s[ci_key][1]:.3f}"]
        if [a["value"], a["lo"], a["hi"]] != want or a["raw"] != [s[key], *s[ci_key]]:
            problems.append(f"auroc {name} differs from summary.json")

    for stratum in data["auroc"]["strata"]:
        src = s["by_prediction_type"][stratum["name"]]
        if (stratum["n"], stratum["correct"], stratum["auroc"]) != (src["n"], src["correct"], f"{src['auroc_agreement']:.3f}"):
            problems.append(f"stratum {stratum['name']} differs from summary.json")

    agents = {"ReAct": "deep_research_react", "Search-o1": "deep_research_search_o1", "Search-R1": "deep_research_search_r1"}
    for row in data["paper_wiki1"]:
        a = wiki1["agents"][agents[row["agent"]]]
        want = [f"{x:.2f}" for x in [a["em_pct"]] + [a["sm_pct"][t] for t in ("10.0", "20.0", "50.0", "90.0")]]
        if row["cells"] != want:
            problems.append(f"Wiki1 row {row['agent']} differs from wiki1-rescore.json")

    cols = ["em", "10.0", "20.0", "50.0", "90.0"]
    for row in data["paper_wiki2"]:
        a = s["replay_table5_wiki2"][agents[row["agent"]]]
        want = [{"col": cols.index(c), "ours": f"{a['ours'][c]:.2f}", "printed": f"{a['ours'][c] - 0.01:.2f}"} for c in a["cells_off"]]
        if row["off"] != want:
            problems.append(f"Wiki2 replay row {row['agent']} differs from summary.json")
        for cell in row["off"]:
            if cell["ours"] not in claims["C26"]["display_values"] or cell["printed"] not in claims["C26"]["display_values"]:
                problems.append(f"Wiki2 replay cell {row['agent']} {cell} is not a C26 display value")

    if (data["validation"]["passed"], data["validation"]["n_checks"], data["validation"]["corruptions"], data["validation"]["corruptions_rejected"]) != (
            val["passed"], val["n_checks"], len(val["corruption_tests"]), sum(1 for x in val["corruption_tests"] if x["rejected"])):
        problems.append("validation fields differ from the validation record")

    # AMENDMENT-2 decisions and the AMENDMENT-1 strata, back to their summaries and the claims they cite
    a2 = load("results/amendment/a2-ecommerce/summary.json")
    by_key = {d["name"].split(":")[0].split(" ")[0]: d for d in a2["decisions"]}

    def signed(v):
        return f"minus {abs(v):.3f}" if v < 0 else f"{v:.3f}"

    e = data["ecommerce"]
    if (e["n"], e["units"], e["positives"]) != (a2["n"], a2["pooled_targets"]["units"], a2["pooled_targets"]["positives"]):
        problems.append("ecommerce n, units or positives differ from the AMENDMENT-2 summary")
    for d in e["decisions"]:
        src = by_key[d["id"]]
        if d["raw"] is not None:
            want = [signed(src["estimate"]), signed(src["interval"][0]), signed(src["interval"][1])]
            if [d["value"], d["lo"], d["hi"]] != want or d["raw"] != [src["estimate"], *src["interval"]]:
                problems.append(f"ecommerce decision {d['id']} differs from the AMENDMENT-2 summary")
            for shown in (d["value"], d["lo"], d["hi"]):
                if shown.replace("minus ", "") not in claims[d["claim"]]["display_values"]:
                    problems.append(f"ecommerce decision {d['id']} shows {shown}, not a display value of {d['claim']}")
        if d["null"] != src["null_value"] or d["floor"]["value"] != src["floors"][0]["value"]:
            problems.append(f"ecommerce decision {d['id']} null or floor differs")
        supported = src["outcome"] == "supported"
        if supported != (d["outcome"] == "supported"):
            problems.append(f"ecommerce decision {d['id']} outcome {d['outcome']} against the sealed {src['outcome']}")
    a1 = load("results/amendment/a1-wiki2/summary.json")
    q = a1["search_o1"]["query_bootstrap"]
    for st in data["wiki2_amendment"]["strata"]:
        for key, node in (("auroc", q[st["name"]]["auroc_k"]), ("excess", q[st["name"]]["excess_k"])):
            if st[key]["raw"] != [node["point"], *node["ci95"]]:
                problems.append(f"Wiki2 stratum {st['name']} {key} differs from the AMENDMENT-1 summary")
    if data["wiki2_amendment"]["null"]["raw"] != [q["all"]["null_auroc_k"]["point"], *q["all"]["null_auroc_k"]["ci95"]]:
        problems.append("Wiki2 null differs from the AMENDMENT-1 summary")
    aval = load("results/amendment-validation.json")
    av = data["validation"]["amendment"]
    if (av["passed"], av["n_checks"], av["corruptions"], av["corruptions_rejected"]) != (
            aval["passed"], len(aval["checks"]), len(aval["corruption_tests"]), sum(1 for x in aval["corruption_tests"] if x["rejected"])):
        problems.append("amendment validation fields differ from the record")

    # AMENDMENT-3: the Table 5 parse reading and its validator, back to the summary and the record
    a3 = load("results/amendment/a3-parse/summary.json")
    w2 = a3["splits"]["wiki2_test"]["parse_conditioned_em"]
    for row in data["parse_table5"]["rows"]:
        src = w2[agents[row["agent"]]]
        p, o = src["among_parsed"], src["overall"]
        if row["parsed"]["raw"] != [100 * p["rate"], 100 * p["cp95"][0], 100 * p["cp95"][1]] or row["overall"]["raw"] != [100 * o["rate"]] * 3:
            problems.append(f"Table 5 parse row {row['agent']} differs from the AMENDMENT-3 summary")
        if (row["parsed"]["count"], row["parsed"]["n"].replace(",", "")) != (str(p["count"]), str(p["n"])):
            problems.append(f"Table 5 parse row {row['agent']} counts differ from the AMENDMENT-3 summary")
        for shown in (row["parsed"]["count"], row["parsed"]["n"], row["parsed"]["rate"], row["parsed"]["lo"], row["parsed"]["hi"], row["overall"]["rate"]):
            if shown not in claims[row["claim"]]["display_values"]:
                problems.append(f"Table 5 parse row {row['agent']} shows {shown}, not a display value of {row['claim']}")
    d3 = {d["name"].split(":")[0]: d for d in a3["decisions"]}
    for d in data["parse_table5"]["diffs"]:
        src = d3[d["id"]]
        if d["raw"] != [src["estimate"], *src["interval"]] or [d["value"], d["lo"], d["hi"]] != [signed(src["estimate"]), signed(src["interval"][0]), signed(src["interval"][1])] or d["outcome"] != src["outcome"]:
            problems.append(f"Table 5 difference {d['id']} differs from the AMENDMENT-3 summary")
    v3 = load("results/amendment-3-validation.json")
    # results/rerun.json now holds the AMENDMENT-4 rerun
    r3 = load("results/rerun.v3.json")
    a3v = data["validation"]["amendment3"]
    if (a3v["passed"], a3v["n_checks"], a3v["corruptions"], a3v["corruptions_rejected"], a3v["rerun_matched"], a3v["rerun_compared"]) != (
            v3["passed"], len(v3["checks"]), len(v3["corruption_tests"]), sum(1 for x in v3["corruption_tests"] if x["rejected"]), r3["matched"], str(len(r3["compared"]))):
        problems.append("AMENDMENT-3 validation fields differ from the record")

    # AMENDMENT-4: the hero readings, the Ecommerce counts by agreement, the category intervals, the leave-one-category-out
    # values, the permutation nulls and the validator, back to the summaries and records
    a4 = load("results/amendment/a4-category/summary.json")
    ex, ec = a4["extractor_audit"], a4["ecommerce_category"]
    w2pc = a3["splits"]["wiki2_test"]["parse_conditioned_em"]
    want_read = {
        "all": [(r, ex["wiki2_test"]["cells"][agents[r]]["sealed_first_number"]["em_count"]) for r in ("Search-o1", "ReAct", "Search-R1")],
        "common": [(r, w2pc[agents[r]]["among_all_three_agents_parsed"]["count"]) for r in ("Search-o1", "ReAct", "Search-R1")],
        "words": [(r, ex["wiki2_test"]["cells"][agents[r]]["scale_aware_with_words"]["em_count"]) for r in ("ReAct", "Search-R1")],
    }
    for reading in data["readings"]:
        got = [(row["agent"], row["raw"][0]) for row in reading["rows"]]
        if got != want_read[reading["id"]] or any(row["count"] != str(row["raw"][0]) for row in reading["rows"]):
            problems.append(f"hero reading {reading['id']} differs from the summaries")
        for row in reading["rows"]:
            for shown in (row["count"], row["n"]):
                if shown is not None and shown not in claims[row["claim"]]["display_values"]:
                    problems.append(f"hero reading {reading['id']} shows {shown}, not a display value of {row['claim']}")
    cat = data["category"]
    for row in cat["k_rows"]:
        src = ec["k_by_correctness"]["pooled"][f"k={row['k']}"]
        if (row["correct"], row["total"]) != (src["correct"], src["correct"] + src["wrong"]):
            problems.append(f"Ecommerce k={row['k']} counts differ from the AMENDMENT-4 summary")
    qb, cb = ec["query_bootstrap"]["pooled"], ec["category_cluster_bootstrap"]["pooled"]
    nodes = [qb["excess_bin"], cb["excess_bin"], qb["excess_catbin"], cb["excess_catbin"], qb["diff_s_minus_b"], cb["diff_s_minus_b"]]
    for row, node in zip(cat["rows"], nodes):
        if row["raw"] != [node["point"], *node["ci95"]] or [row["value"], row["lo"], row["hi"]] != [signed(node["point"]), signed(node["ci95"][0]), signed(node["ci95"][1])]:
            problems.append(f"category row '{row['label']}' differs from the AMENDMENT-4 summary")
        for shown in (row["value"], row["lo"], row["hi"]):
            if shown.replace("minus ", "") not in claims[row["claim"]]["display_values"]:
                problems.append(f"category row '{row['label']}' shows {shown}, not a display value of {row['claim']}")
    if cat["loco"]["values"] != sorted(ec["leave_one_category_out"]["per_category_excess_bin"].values()):
        problems.append("leave-one-category-out values differ from the AMENDMENT-4 summary")
    pn = ec["permutation_null"]
    for row, key in zip(cat["permutations"], ("within_bin_uncoupled_a3", "coupled_within_category", "category_within_bin_strict")):
        if row["raw"] != [pn[key]["null_mean"], *pn[key]["null_2_5_97_5"]]:
            problems.append(f"permutation row {key} differs from the AMENDMENT-4 summary")
    v4, r4 = load("results/amendment-4-validation.public.json"), load("results/rerun.json")
    a4v = data["validation"]["amendment4"]
    if (a4v["passed"], a4v["n_checks"], a4v["corruptions"], a4v["corruptions_rejected"], a4v["rerun_matched"], a4v["rerun_compared"]) != (
            v4["passed"], v4["n_checks"], len(v4["corruption_tests"]), sum(1 for x in v4["corruption_tests"] if x["rejected"]), r4["matched"], str(len(r4["compared"]))):
        problems.append("AMENDMENT-4 validation fields differ from the record")

    # the two static AMENDMENT-4 tables on the page, cell by cell against the summary
    page_html = open(os.path.join(DIST, "index.html"), encoding="utf-8").read()
    kinds = re.search(r'<table class="data-table kinds-table[^"]*".*?<tbody>(.*?)</tbody>', page_html, flags=re.S)
    runs = [("wiki2_test", a) for a in agents] + [("ecommerce_test", a) for a in agents]
    rows = re.findall(r"<tr>(.*?)</tr>", kinds.group(1), flags=re.S) if kinds else []
    if len(rows) != len(runs):
        problems.append("the table of outputs with no number does not have six rows")
    for (split, agent), tr in zip(runs, rows):
        u = ex[split]["unparsed"][agents[agent]]
        want = [u["unparsed"], u["unparsed_classes"]["refusal"], u["unparsed_classes"]["non_numeric_answer"], u["unparsed_classes"]["empty"], u["unparsed_classes"]["number_in_words"]]
        cells_txt = re.findall(r"<td[^>]*>(.*?)</td>", tr)
        got = [0 if t == "none" else int(t.replace(",", "")) for t in cells_txt]
        if got != want or u["unparsed_classes"]["placeholder"] != 0 or agent not in tr:
            problems.append(f"unscored-output row {agent} {split} differs from the AMENDMENT-4 summary: {got} against {want}")
    ext = re.search(r'<table class="data-table extractor-table[^"]*".*?<tbody>(.*?)</tbody>', page_html, flags=re.S)
    erows = re.findall(r"<tr>(.*?)</tr>", ext.group(1), flags=re.S) if ext else []
    names = ["sealed_first_number", "last_number", "scale_aware_first", "scale_aware_with_words"]
    if len(erows) != 4:
        problems.append("the extractor table does not have four rows")
    for name, tr in zip(names, erows):
        cells_txt = re.findall(r"<td[^>]*>(.*?)</td>", tr)
        cells_n = sum(ex[sp]["printed_cell_matches"][name]["rounding_matches"] for sp in ex)
        r1 = [f"{ex[sp]['cells']['deep_research_search_r1'][name]['completion_rate']:.3f}" for sp in ("wiki2_test", "ecommerce_test")]
        if [cells_txt[0], cells_txt[1], cells_txt[2]] != [str(cells_n), *r1]:
            problems.append(f"extractor row {name} differs from the AMENDMENT-4 summary: {cells_txt[:3]}")
        moved = [r for sp in ex for r in ex[sp]["rankings_that_move"] if r["extractor"] == name]
        if (name == "sealed_first_number") != (not moved):
            problems.append(f"extractor row {name} ranking moves disagree with the summary")
    if sum(len(ex[sp]["rankings_that_move"]) for sp in ex) != 8:
        problems.append("the summary does not list 8 ranking moves")

    allow_path = os.path.join(os.path.dirname(__file__), "..", "claims-allow.txt")
    structural = {line.strip() for line in open(allow_path) if line.strip() and not line.startswith("#")} if os.path.exists(allow_path) else set()
    page = open(os.path.join(DIST, "index.html"), encoding="utf-8").read()
    tagged = re.findall(r'<(\w+)[^>]*\sdata-claim="([^"]+)"[^>]*>(.*?)</\1>', page, flags=re.S)
    for _tag, ids, inner in tagged:
        ids = ids.split()
        missing = [i for i in ids if i not in claims]
        if missing:
            problems.append(f"page tags unknown claim ids {missing}")
            continue
        allowed = set(structural)
        for i in ids:
            for v in claims[i]["display_values"]:
                allowed.update(m.group(1).replace(",", "") + (("." + m.group(2)) if m.group(2) else "") for m in NUMBER.finditer(v))
        text = html.unescape(re.sub(r"<[^>]+>", " ", inner))
        for m in NUMBER.finditer(text):
            tok = m.group(1).replace(",", "") + (("." + m.group(2)) if m.group(2) else "")
            if tok not in allowed:
                problems.append(f"page number {tok} tagged {ids} is not a display value of those claims")

    for p in problems:
        print("FAIL", p)
    print(f"projection check: {len(tagged)} tagged page elements, {len(data['claims'])} claims;", "FAIL" if problems else "PASS")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
