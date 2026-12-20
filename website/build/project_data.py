"""Write public/data.json from validated results only.

Fails if a validation did not pass, if a shipped input changed after it was validated, or if any figure the
page shows is not among the display values of the claim it cites. Inputs under private/ are not shipped in the
public release; their hashes are checked when the files are present and listed as not shipped otherwise.
"""
import hashlib
import json
import os

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "data.json")
SUMMARY = "results/extension/main/summary.json"
VALIDATION = "results/main-independent-validation.json"
A1 = "results/amendment/a1-wiki2/summary.json"
A2 = "results/amendment/a2-ecommerce/summary.json"
A_VALIDATION = "results/amendment-validation.json"
A3 = "results/amendment/a3-parse/summary.json"
A3_VALIDATION = "results/amendment-3-validation.json"
A4 = "results/amendment/a4-category/summary.json"
A4_VALIDATION = "results/amendment-4-validation.public.json"
AGENTS = {"deep_research_react": "ReAct", "deep_research_search_o1": "Search-o1", "deep_research_search_r1": "Search-R1"}


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def load(rel):
    with open(os.path.join(PKG, rel)) as f:
        return json.load(f)


def check_validations():
    checked, not_shipped = [], []
    names = sorted(f for f in os.listdir(os.path.join(PKG, "results")) if f.endswith("-validation.json"))
    # The public release withholds the two full records that contain benchmark text.
    # Their metadata-redacted copies retain the same outcomes and input hashes.
    for name in ("amendment-4-validation.public.json", "amendment-4-rerun-validation.public.json"):
        full = name.replace(".public.json", ".json")
        if full not in names:
            assert os.path.isfile(os.path.join(PKG, "results", name)), f"required public validation missing: {name}"
            names.append(name)
    names.sort()
    assert names, "no validation results"
    for name in names:
        rec = load(os.path.join("results", name))
        assert rec["passed"] is True, f"{name} did not pass"
        for rel, digest in rec["inputs"].items():
            # the AMENDMENT-3 validators name a released file by split and run, not by path
            if "/" in rel and rel.count("/") == 1 and rel.split("/")[0].endswith("_test"):
                split, run = rel.split("/")
                rel = f"private/data/trqa_results/{split}/generation_{run}/evaluation_results_per_query_metrics.jsonl"
            path = os.path.join(PKG, rel)
            if not os.path.exists(path):
                assert rel.startswith("private/"), f"{rel} named by {name} is missing"
                not_shipped.append(rel)
                continue
            assert sha256(path) == digest, f"{rel} changed after {name}"
            checked.append(rel)
    return names, sorted(set(checked)), sorted(set(not_shipped))


def pct(num, den):
    return f"{100 * num / den:.1f}%"


def grouped(n):
    return f"{n:,}"


class Claims:
    def __init__(self, claims):
        self.by_id = {c["id"]: c for c in claims}

    def signed(self, cid, value, digits=3):
        """A signed value as the page writes it: 'minus 0.015' when negative, its magnitude a display value."""
        text = self.figure(cid, f"{abs(value):.{digits}f}")
        return f"minus {text}" if value < 0 else text

    def figure(self, cid, value):
        """Return value unchanged after asserting that the claim lists it as a display value."""
        assert value in self.by_id[cid]["display_values"], f"{value} is not a display value of {cid}"
        return value


def main():
    names, checked, not_shipped = check_validations()
    claims_all = load("claims.json")["claims"]
    cl = Claims(claims_all)
    s = load(SUMMARY)
    val = load(VALIDATION)
    rerun = load("results/rerun.v2.json")
    # results/rerun.json now holds the AMENDMENT-4 rerun, so the AMENDMENT-3 one is read from its kept copy
    rerun3 = load("results/rerun.v3.json")
    rerun4 = load("results/rerun.json")
    wiki1 = load("results/baseline/wiki1-rescore.json")
    n, correct = s["n"], s["correct"]

    rows = {}
    for score, key, cid in (("agreement", "agreement_by_label", "C6"), ("control", "control_by_label", "C7")):
        rows[score] = []
        for k in ("2", "1", "0"):
            right, wrong = s[key][k]
            total = right + wrong
            rows[score].append({"k": int(k), "correct": right, "total": total, "claim": cid,
                                "shown": [cl.figure(cid, str(right)), cl.figure(cid, grouped(total)), cl.figure(cid, pct(right, total))]})
        assert sum(r["total"] for r in rows[score]) == n and sum(r["correct"] for r in rows[score]) == correct

    gate = s["gate_dev_threshold"]
    thresholds = {}
    for score, key in (("agreement", "agreement_by_label"), ("control", "control_by_label")):
        thresholds[score] = []
        for t in (0, 1, 2):
            right = sum(s[key][str(k)][0] for k in (0, 1, 2) if k >= t)
            answered = sum(sum(s[key][str(k)]) for k in (0, 1, 2) if k >= t)
            entry = {"t": t, "answered": answered, "n": n, "correct": right, "correct_total": correct}
            if t == 0:
                cid = "C8"
                entry["interval"] = [cl.figure(cid, f"{100 * gate['overall_accuracy_cp95'][0]:.1f}%"),
                                     cl.figure(cid, f"{100 * gate['overall_accuracy_cp95'][1]:.1f}%")]
                entry["shown"] = {"answered": cl.figure(cid, grouped(answered)), "accuracy": cl.figure(cid, pct(right, answered)),
                                  "coverage": None, "correct": None}
                entry["claims"] = ["C8", "C1"]
            elif score == "agreement" and t == 1:
                assert (answered, right) == (gate["answered"], gate["correct_among_answered"])
                cid = "C8"
                entry["interval"] = [cl.figure(cid, f"{100 * gate['accuracy_answered_cp95'][0]:.1f}%"),
                                     cl.figure(cid, f"{100 * gate['accuracy_answered_cp95'][1]:.1f}%")]
                entry["shown"] = {"answered": cl.figure(cid, str(answered)), "accuracy": cl.figure(cid, pct(right, answered)),
                                  "coverage": cl.figure(cid, pct(answered, n)), "correct": cl.figure("C9", str(right))}
                entry["claims"] = ["C8", "C9", "C10"]
            elif score == "agreement" and t == 2:
                cid = "C23"
                entry["interval"] = None
                entry["shown"] = {"answered": cl.figure(cid, str(answered)), "accuracy": cl.figure(cid, pct(right, answered)),
                                  "coverage": cl.figure(cid, pct(answered, n)), "correct": cl.figure(cid, str(right))}
                entry["claims"] = ["C23", "C6"]
            else:
                cid = "C24"
                entry["interval"] = None
                entry["shown"] = {"answered": cl.figure(cid, str(answered)), "accuracy": cl.figure(cid, pct(right, answered)),
                                  "coverage": cl.figure(cid, pct(answered, n)), "correct": cl.figure(cid, str(right))}
                entry["claims"] = ["C24", "C7"]
            thresholds[score].append(entry)

    def ci(v, lo_hi, cid):
        return {"value": cl.figure(cid, f"{v:.3f}"), "lo": cl.figure(cid, f"{lo_hi[0]:.3f}"), "hi": cl.figure(cid, f"{lo_hi[1]:.3f}"),
                "raw": [v, lo_hi[0], lo_hi[1]], "claim": cid}

    auroc = {
        "agreement": ci(s["auroc_agreement"], s["auroc_agreement_ci95"], "C1"),
        "control": ci(s["auroc_control"], s["auroc_control_ci95"], "C2"),
        "diff": ci(s["auroc_diff"], s["auroc_diff_ci95"], "C3"),
        "strata": [
            {"name": "small_integer_0_to_100", "n": s["by_prediction_type"]["small_integer_0_to_100"]["n"],
             "correct": s["by_prediction_type"]["small_integer_0_to_100"]["correct"],
             "auroc": cl.figure("C12", f"{s['by_prediction_type']['small_integer_0_to_100']['auroc_agreement']:.3f}"), "claim": "C12"},
            {"name": "other", "n": s["by_prediction_type"]["other"]["n"], "correct": s["by_prediction_type"]["other"]["correct"],
             "auroc": cl.figure("C12", f"{s['by_prediction_type']['other']['auroc_agreement']:.3f}"), "claim": "C12"},
        ],
        "each_agent": [{"agent": AGENTS[e["target"]], "correct": e["correct"], "auroc": cl.figure("C14", f"{e['auroc_agreement']:.3f}"), "claim": "C14"}
                       for e in s["each_agent_as_target"]],
    }

    paper_wiki1 = []
    for key, name in AGENTS.items():
        a = wiki1["agents"][key]
        cells = [a["em_pct"]] + [a["sm_pct"][t] for t in ("10.0", "20.0", "50.0", "90.0")]
        paper_wiki1.append({"agent": name, "cells": [cl.figure("C25", f"{x:.2f}") for x in cells], "claim": "C25"})
    assert wiki1["cells_off"] == [] and wiki1["cells_compared"] == 15

    # Wiki2 replay: which of the 15 printed Table 5 cells our re-score matches; a differing cell shows ours and the
    # printed value, both display values of C26, and the gap must be the 0.01 that C18 states
    cols = ["em", "10.0", "20.0", "50.0", "90.0"]
    paper_wiki2 = []
    for key, name in AGENTS.items():
        a = s["replay_table5_wiki2"][key]
        assert a["em_record_mismatches"] == 0 and a["sm_record_mismatches"] == 0
        off = []
        for c in a["cells_off"]:
            ours = f"{a['ours'][c]:.2f}"
            printed = f"{a['ours'][c] - 0.01:.2f}"
            off.append({"col": cols.index(c), "ours": cl.figure("C26", ours), "printed": cl.figure("C26", printed)})
        paper_wiki2.append({"agent": name, "off": off, "claim": "C26"})
    assert sum(len(r["off"]) for r in paper_wiki2) == 5 and cl.figure("C18", "0.01")


    # AMENDMENT-2, the confirmatory test on TRQA-Ecommerce: each sealed decision with its claim; S8's numbers are in no
    # claim, so it carries its outcome and floor only
    a2 = load(A2)
    dec = {d["name"].split(":")[0].split(" ")[0]: d for d in a2["decisions"]}
    spec = [("P1", "C27", "Excess AUROC over the chance-collision null", "diff"),
            ("S2", "C30", "Excess inside small-integer predictions", "diff"),
            ("S7", "C29", "Excess with Search-o1 alone as the target", "diff"),
            ("S4", "C32", "AUROC(k) minus AUROC(c), pooled analogue of H2", "diff"),
            ("S5", "C33", "Excess(k) minus excess(c)", "diff"),
            ("S6", "C34", "Accuracy(k) minus accuracy(c) at the control's coverage", "diff"),
            ("S3", "C31", "AUROC of the agreement count, pooled analogue of H1", "auroc"),
            ("S1", "C41", "Within-value concordance of the agreement count", "auroc"),
            ("S8", "C29", "AUROC with Search-o1 alone as the target", "auroc")]
    outcome_text = {"supported": "supported", "inconclusive": "inconclusive", "inconclusive (floor not met)": "inconclusive by the floor"}
    decisions = []
    for key, cid, label, scale in spec:
        d = dec[key]
        entry = {"id": key, "label": label, "scale": scale, "claim": cid, "null": d["null_value"],
                 "outcome": outcome_text[d["outcome"]], "floor": {"value": d["floors"][0]["value"], "min": d["floors"][0]["min"]}}
        if key == "S8":
            entry.update({"value": None, "lo": None, "hi": None, "raw": None})
            cl.figure(cid, str(entry["floor"]["value"]))
            cl.figure(cid, str(entry["floor"]["min"]))
        else:
            entry.update({"value": cl.signed(cid, d["estimate"]), "lo": cl.signed(cid, d["interval"][0]), "hi": cl.signed(cid, d["interval"][1]),
                          "raw": [d["estimate"], d["interval"][0], d["interval"][1]]})
        decisions.append(entry)
    assert dec["P1"]["outcome"] == "supported" and dec["S5"]["outcome"] == "inconclusive"
    ecommerce = {"split": "TRQA-Ecommerce test", "n": a2["n"], "units": a2["pooled_targets"]["units"],
                 "positives": a2["pooled_targets"]["positives"],
                 "shown": {"n": cl.figure("C27", str(a2["n"])), "units": cl.figure("C27", grouped(a2["pooled_targets"]["units"])),
                           "positives": cl.figure("C27", str(a2["pooled_targets"]["positives"]))},
                 "correct_by_agent": {AGENTS[k]: cl.figure("C29", str(a2["rescore"][k]["em_count"])) for k in AGENTS},
                 "decisions": decisions}

    # AMENDMENT-1 on Wiki2 (exploratory): the two strata with intervals, and the chance-collision null for Search-o1
    a1 = load(A1)
    q = a1["search_o1"]["query_bootstrap"]
    sizes = a1["search_o1"]["descriptives"]["strata_sizes"]

    def iv(node, cid):
        return {"value": cl.figure(cid, f"{node['point']:.3f}"), "lo": cl.figure(cid, f"{node['ci95'][0]:.3f}"),
                "hi": cl.figure(cid, f"{node['ci95'][1]:.3f}"), "raw": [node["point"], *node["ci95"]], "claim": cid}

    wiki2_amendment = {
        "strata": [{"name": name, "n": sizes[name]["n"], "correct": sizes[name]["correct"],
                    "shown": [cl.figure("C12", str(sizes[name]["n"])), cl.figure("C12", str(sizes[name]["correct"]))],
                    "auroc": iv(q[name]["auroc_k"], "C12"), "excess": iv(q[name]["excess_k"], "C36")}
                   for name in ("small_integer_0_to_100", "other_parsed")],
        "null": iv(q["all"]["null_auroc_k"], "C35"),
        "excess": iv(q["all"]["excess_k"], "C35"),
    }
    assert wiki2_amendment["strata"][0]["n"] + wiki2_amendment["strata"][1]["n"] + (a1["n"] - sizes["target_parsed"]["n"]) == n
    aval = load(A_VALIDATION)

    # AMENDMENT-3 (sensitivity, post hoc): Table 5 on Wiki2 read among outputs that hold a number, for the two agents
    # whose order it reverses, and the two paired differences; every figure is a display value of C52 or C53
    a3 = load(A3)
    w2 = a3["splits"]["wiki2_test"]["parse_conditioned_em"]
    d3 = {d["name"].split(":")[0]: d for d in a3["decisions"]}

    def pc(cid, x):
        return cl.figure(cid, f"{100 * x:.2f}%")

    parse_rows = []
    for key in ("deep_research_react", "deep_research_search_o1"):
        p, o = w2[key]["among_parsed"], w2[key]["overall"]
        assert o["count"] == p["count"] and w2[key]["correct_but_unparsed"] == 0
        parse_rows.append({"agent": AGENTS[key], "claim": "C52",
                           "parsed": {"count": cl.figure("C52", str(p["count"])), "n": cl.figure("C52", grouped(p["n"])),
                                      "rate": pc("C52", p["rate"]), "lo": pc("C52", p["cp95"][0]), "hi": pc("C52", p["cp95"][1]),
                                      "raw": [100 * p["rate"], 100 * p["cp95"][0], 100 * p["cp95"][1]]},
                           "overall": {"n": cl.figure("C52", grouped(o["n"])), "rate": pc("C52", o["rate"]),
                                       "raw": [100 * o["rate"]] * 3}})
    parse_diffs = []
    for key, cid, label in (("W1", "C52", "ReAct minus Search-o1, among outputs that hold a number"),
                            ("W2", "C53", "ReAct minus Search-o1, over all 1,258 questions")):
        d = d3[key]
        parse_diffs.append({"id": key, "label": label, "claim": cid, "outcome": d["outcome"],
                            "value": cl.signed(cid, d["estimate"]), "lo": cl.signed(cid, d["interval"][0]), "hi": cl.signed(cid, d["interval"][1]),
                            "raw": [d["estimate"], *d["interval"]]})
    assert all(d["outcome"] == "inconclusive" for d in parse_diffs) and cl.figure("C52", "1,258")
    a3val = load(A3_VALIDATION)

    # AMENDMENT-4 (post hoc sensitivity): the Wiki2 exact-match readings for the hero, the Ecommerce agreement counts
    # by correctness, the category-aware intervals, the leave-one-category-out values and the permutation nulls
    a4 = load(A4)
    ex = a4["extractor_audit"]
    cells4 = ex["wiki2_test"]["cells"]
    common = a3["splits"]["wiki2_test"]["parse_conditioned_em"]
    order = ("deep_research_search_o1", "deep_research_react", "deep_research_search_r1")

    def count_row(key, cid, count, n):
        return {"agent": AGENTS[key], "claim": cid, "count": cl.figure(cid, str(count)), "n": cl.figure(cid, grouped(n)), "raw": [count] * 3}

    readings = [
        {"id": "all", "claim": "C18", "title": "All 1,258 questions, first-number rule as printed",
         "rows": [count_row(k, "C18", cells4[k]["sealed_first_number"]["em_count"], ex["wiki2_test"]["n"]) for k in order]},
        {"id": "common", "claim": "C53", "title": "The 529 questions where all three agents give a number",
         "rows": [count_row(k, "C53", common[k]["among_all_three_agents_parsed"]["count"], common[k]["among_all_three_agents_parsed"]["n"]) for k in order]},
        {"id": "words", "claim": "C69", "title": "All 1,258 questions with spelled-out numbers read (ReAct and Search-R1)",
         "rows": [{"agent": AGENTS[k], "claim": "C69", "count": cl.figure("C69", str(cells4[k]["scale_aware_with_words"]["em_count"])),
                   "n": None, "raw": [cells4[k]["scale_aware_with_words"]["em_count"]] * 3}
                  for k in ("deep_research_react", "deep_research_search_r1")]},
    ]
    for r in readings[1]["rows"]:
        cl.figure("C53", r["n"])
    assert [r["count"] for r in readings[0]["rows"]] == ["77", "67", "61"] and cl.figure("C18", "1,258")
    assert [r["count"] for r in readings[1]["rows"]] == ["42", "41", "41"]
    assert [r["count"] for r in readings[2]["rows"]] == ["68", "70"]

    ec = a4["ecommerce_category"]
    kb = ec["k_by_correctness"]
    k_rows = []
    for k, name in (("2", "Both other agents agree"), ("1", "One other agent agrees"), ("0", "Neither agrees")):
        right, wrong = kb["pooled"][f"k={k}"]["correct"], kb["pooled"][f"k={k}"]["wrong"]
        k_rows.append({"k": int(k), "name": name, "correct": right, "total": right + wrong, "claim": "C60",
                       "shown": [cl.figure("C60", str(right)), cl.figure("C60", grouped(wrong))]})
    assert sum(r["total"] for r in k_rows) == a2["pooled_targets"]["units"] and sum(r["correct"] for r in k_rows) == a2["pooled_targets"]["positives"]
    assert kb["correct_units_with_k_ge_1"] == 19 and kb["distinct_questions_behind_them"] == 8

    def node_iv(node, cid):
        return {"value": cl.signed(cid, node["point"]), "lo": cl.signed(cid, node["ci95"][0]), "hi": cl.signed(cid, node["ci95"][1]),
                "raw": [node["point"], *node["ci95"]], "claim": cid}

    qb, cb = ec["query_bootstrap"]["pooled"], ec["category_cluster_bootstrap"]["pooled"]
    category_rows = [
        {"label": "Excess over the within-magnitude null, question bootstrap", "tone": "c", **node_iv(qb["excess_bin"], "C61")},
        {"label": "Same excess, category-cluster bootstrap", "tone": "a", **node_iv(cb["excess_bin"], "C61")},
        {"label": "Excess over the category-within-bin null, question bootstrap", "tone": "c", **node_iv(qb["excess_catbin"], "C62")},
        {"label": "Same excess, category-cluster bootstrap", "tone": "a", **node_iv(cb["excess_catbin"], "C62")},
        {"label": "AUROC(s) minus AUROC(b), question bootstrap", "tone": "open", **node_iv(qb["diff_s_minus_b"], "C64")},
        {"label": "Same difference, category-cluster bootstrap (boundary)", "tone": "open", **node_iv(cb["diff_s_minus_b"], "C64")},
    ]
    loo = ec["leave_one_category_out"]
    values = sorted(loo["per_category_excess_bin"].values())
    assert len(values) == ec["spread"]["categories"] == 63 and loo["categories_where_excess_le_0"] == 0
    loco = {"claim": "C63", "values": values, "n": cl.figure("C63", str(len(values))),
            "min": cl.figure("C63", f"{values[0]:.3f}"), "max": cl.figure("C63", f"{values[-1]:.3f}"),
            "full": cl.figure("C61", f"{cb['excess_bin']['point']:.3f}"), "full_raw": cb["excess_bin"]["point"],
            "drop_top": cl.figure("C63", f"{loo['drop_top_category']['excess_bin']:.3f}")}
    pn = ec["permutation_null"]
    perm_rows = []
    for key, cid, label in (("within_bin_uncoupled_a3", "C51", "Each agent cycled within its own magnitude bins (AMENDMENT-3)"),
                            ("coupled_within_category", "C65", "One donor question for all three agents, same category"),
                            ("category_within_bin_strict", "C65", "Donor from the same category and magnitude bin")):
        m = pn[key]
        assert m["permutations"] == 10000 and m["p_one_sided"] < 0.0002
        perm_rows.append({"label": label, "claim": cid, "value": cl.figure(cid, f"{m['null_mean']:.3f}"),
                          "lo": cl.figure(cid, f"{m['null_2_5_97_5'][0]:.3f}"), "hi": cl.figure(cid, f"{m['null_2_5_97_5'][1]:.3f}"),
                          "raw": [m["null_mean"], *m["null_2_5_97_5"]]})
    observed = cl.figure("C65", f"{pn['within_bin_uncoupled_a3']['observed']:.3f}")
    kinds = []
    for split, cid, label in (("wiki2_test", "C66", "Wiki2"), ("ecommerce_test", "C67", "Ecommerce")):
        for key in AGENTS:
            u = ex[split]["unparsed"][key]
            cls = u["unparsed_classes"]
            assert cls["placeholder"] == 0 and sum(cls.values()) == u["unparsed"]
            kinds.append({"run": f"{AGENTS[key]}, {label}", "claim": cid, "n": ex[split]["n"], "unparsed": u["unparsed"],
                          "shown": cl.figure(cid, str(u["unparsed"])),
                          "parts": [cls["refusal"], cls["non_numeric_answer"], cls["empty"], cls["number_in_words"]]})
    a4val = load(A4_VALIDATION)
    assert a4val["passed"] is True and rerun4["matched"] is True and not rerun4["differences"]

    data = {
        "schema": 1,
        "package_version": "1.0.0",
        "study": {"split": "TRQA-Wiki2 test", "n": n, "correct": correct, "target": "Search-o1",
                  "peers": ["ReAct", "Search-R1"], "control_peers": ["Qwen2.5-7B closed-book", "Qwen2.5-7B with one E5 retrieval step"],
                  "source": "Hugging Face mahtaa/trqa_experiments, revision a95f566"},
        "ledger": rows,
        "thresholds": thresholds,
        "rule_fixed_before_seal": 1,
        "auroc": auroc,
        "paper_wiki1": paper_wiki1,
        "paper_wiki2": paper_wiki2,
        "ecommerce": ecommerce,
        "wiki2_amendment": wiki2_amendment,
        "validation": {"record": VALIDATION, "passed": val["passed"], "n_checks": val["n_checks"], "n_failed": val["n_failed"],
                       "checks_shown": [cl.figure("C19", str(val["n_checks"] - val["n_failed"])), cl.figure("C19", str(val["n_checks"]))],
                       "corruptions_rejected": sum(1 for c in val["corruption_tests"] if c["rejected"]), "corruptions": len(val["corruption_tests"]),
                       "rerun_matched": rerun["matched"], "records_checked": names, "inputs_hash_checked": checked,
                       "inputs_not_shipped": not_shipped,
                       "amendment": {"record": A_VALIDATION, "passed": aval["passed"],
                                     "checks": [cl.figure("C44", str(len(aval["checks"]))), cl.figure("C44", str(len(aval["checks"])))],
                                     "n_checks": len(aval["checks"]),
                                     "checks_passed": sum(1 for c in aval["checks"] if c.get("passed", c.get("ok", True))),
                                     "corruptions": len(aval["corruption_tests"]),
                                     "corruptions_rejected": sum(1 for c in aval["corruption_tests"] if c["rejected"]),
                                     "rerun_compared": cl.figure("C45", str(len(rerun["compared"])))},
                       "amendment3": {"record": A3_VALIDATION, "passed": a3val["passed"], "n_checks": len(a3val["checks"]),
                                      "checks_passed": cl.figure("C57", str(sum(1 for c in a3val["checks"] if c.get("ok", c.get("passed")) is True))),
                                      "checks": cl.figure("C57", str(len(a3val["checks"]))),
                                      "corruptions": len(a3val["corruption_tests"]),
                                      "corruptions_rejected": sum(1 for c in a3val["corruption_tests"] if c["rejected"]),
                                      "rerun_matched": rerun3["matched"], "rerun_compared": cl.figure("C57", str(len(rerun3["compared"])))},
                       "amendment4": {"record": A4_VALIDATION, "passed": a4val["passed"], "n_checks": a4val["n_checks"],
                                      "checks_passed": cl.figure("C72", str(a4val["n_checks"] - a4val["n_failed"])),
                                      "checks": cl.figure("C72", str(a4val["n_checks"])),
                                      "corruptions": len(a4val["corruption_tests"]),
                                      "corruptions_rejected": sum(1 for c in a4val["corruption_tests"] if c["rejected"]),
                                      "rerun_matched": rerun4["matched"], "rerun_compared": cl.figure("C72", str(rerun4["compared"] if isinstance(rerun4["compared"], int) else len(rerun4["compared"])))}},
        "parse_table5": {"split": "TRQA-Wiki2 test", "rows": parse_rows, "diffs": parse_diffs},
        "readings": readings,
        "kinds": kinds,
        "category": {"split": "TRQA-Ecommerce test", "k_rows": k_rows, "rows": category_rows, "loco": loco,
                     "permutations": perm_rows, "observed": observed, "observed_raw": pn["within_bin_uncoupled_a3"]["observed"]},
        "claims": [{k: c[k] for k in ("id", "text", "label", "display_values", "evidence")} for c in claims_all],
    }
    body = json.dumps(data, sort_keys=True)
    data["data_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
    print("wrote", os.path.relpath(OUT, PKG), "sha256", data["data_sha256"][:12], "validations", len(names),
          "hash-checked", len(checked), "not shipped", len(not_shipped))


if __name__ == "__main__":
    main()
