"""Development-slice baseline: re-score the released TRQA-Wiki1 outputs and compare with Table 5."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(PKG, "src"))

import trqa_score as ts  # noqa: E402

RESULTS = os.path.join(PKG, "private", "data", "trqa_results")
TABLE5_WIKI1 = {
    "deep_research_react": {"em": 5.33, "10.0": 9.47, "20.0": 15.38, "50.0": 26.63, "90.0": 37.28},
    "deep_research_search_o1": {"em": 11.24, "10.0": 18.34, "20.0": 24.85, "50.0": 39.05, "90.0": 56.80},
    "deep_research_search_r1": {"em": 10.65, "10.0": 20.12, "20.0": 23.67, "50.0": 43.20, "90.0": 58.58},
}


def main(out_path):
    report = {"split": "wiki1_test", "source": "mahtaa/trqa_experiments@a95f566", "agents": {}, "cells_compared": 0, "cells_off": []}
    for agent, cells in TABLE5_WIKI1.items():
        rows = ts.load_run(RESULTS, "wiki1_test", agent)
        r = ts.rescore(rows)
        report["agents"][agent] = {k: v for k, v in r.items() if not k.endswith("mismatches")}
        report["agents"][agent]["em_record_mismatches"] = len(r["em_record_mismatches"])
        report["agents"][agent]["sm_record_mismatches"] = len(r["sm_record_mismatches"])
        ours = {"em": r["em_pct"], **r["sm_pct"]}
        for key, paper in cells.items():
            report["cells_compared"] += 1
            if abs(ours[key] - paper) > 1e-9:
                report["cells_off"].append({"agent": agent, "cell": key, "paper": paper, "ours": ours[key]})
    with open(out_path, "x") as f:
        json.dump(report, f, indent=1)
        f.write("\n")
    print(json.dumps({"cells_compared": report["cells_compared"], "cells_off": report["cells_off"],
                      **{a: (v["em_count"], v["n"], v["em_record_mismatches"], v["sm_record_mismatches"]) for a, v in report["agents"].items()}}))


if __name__ == "__main__":
    main(sys.argv[1])
