"""Re-read every CLAIMS.md display value from the JSON it cites.

Usage: python scripts/check_claims.py <out.json> [claims.json] [CLAIMS.md]

Checks, per claim: CLAIMS.md has the same text and display list as claims.json; every display value appears in
the claim text; every evidence pointer resolves. Then each display value is traced:

- exact mode, when the claim has "display_sources", a list parallel to "display_values" whose entries are
  {"pointer": "<file>#/<json pointer>", "format": F} or {"pointers": [...], "op": "sum" | "diff" | "ratio" | "share" |
  "count", "format": F}, or {"structural": "<reason>"} for a value that is not data (an interval level, a null).
  F is "round:N" (fixed N decimals), "int", "int_comma", "pct:N" (100 times the value, N decimals, then %),
  or "abs_round:N". The formatted value must equal the display string exactly.
- search mode, otherwise: the value must equal some number under the claim's evidence pointers at the shown
  precision (leaves, sums of two-number lists, a/(a+b) and a/b for two-number lists, list and dict sizes, and
  percentages of these). A value found only this way is marked "traced (search)", which is weaker than exact.
Writes a write-once JSON report and exits 1 if any value is untraced or any structural check fails.
"""
import json
import math
import os
import re
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NUM = re.compile(r"^-?[0-9][0-9,]*(\.[0-9]+)?%?$")


def load_pointer(ref, cache):
    path, _, pointer = ref.partition("#")
    if path not in cache:
        with open(os.path.join(PKG, path)) as f:
            cache[path] = json.load(f)
    node = cache[path]
    for part in [p for p in pointer.lstrip("/").split("/") if p]:
        part = part.replace("~1", "/").replace("~0", "~")
        node = node[int(part)] if isinstance(node, list) else node[part]
    return node


def fmt(value, spec):
    kind, _, arg = spec.partition(":")
    if kind == "round":
        return f"{value:.{int(arg)}f}"
    if kind == "abs_round":
        return f"{abs(value):.{int(arg)}f}"
    if kind == "int":
        return str(int(round(value)))
    if kind == "int_comma":
        return f"{int(round(value)):,}"
    if kind == "pct":
        return f"{100 * value:.{int(arg)}f}%"
    raise ValueError(f"unknown format {spec}")


def derive(values, op):
    if op == "sum":
        return sum(values)
    if op == "diff":
        return values[0] - values[1]
    if op == "ratio":
        return values[0] / values[1]
    if op == "share":
        return values[0] / sum(values)
    if op == "count":
        return len(values[0])
    raise ValueError(f"unknown op {op}")


def numbers_under(node, out):
    if isinstance(node, bool):
        return
    if isinstance(node, (int, float)):
        if not (isinstance(node, float) and math.isnan(node)):
            out.append(float(node))
        return
    if isinstance(node, dict):
        out.append(float(len(node)))
        for v in node.values():
            numbers_under(v, out)
    elif isinstance(node, list):
        out.append(float(len(node)))
        nums = [x for x in node if isinstance(x, (int, float)) and not isinstance(x, bool)]
        if len(nums) == 2 and len(node) == 2:
            a, b = float(nums[0]), float(nums[1])
            out += [a + b, a - b]
            if a + b:
                out.append(a / (a + b))
            if b:
                out.append(a / b)
        for v in node:
            numbers_under(v, out)


def matches(display, candidates):
    text = display.rstrip("%").replace(",", "")
    decimals = len(text.split(".")[1]) if "." in text else 0
    target = float(text)
    scales = (100.0,) if display.endswith("%") else (1.0,)
    for x in candidates:
        for s in scales:
            if f"{x * s:.{decimals}f}" == f"{target:.{decimals}f}" or f"{abs(x * s):.{decimals}f}" == f"{abs(target):.{decimals}f}":
                return True
    return False


def parse_md(text):
    sections = {}
    for block in re.split(r"^## ", text, flags=re.M)[1:]:
        head, _, body = block.partition("\n")
        cid = head.strip()
        paras = [p.strip() for p in body.strip().split("\n\n") if p.strip()]
        disp = re.search(r"^- Display values: (.*)$", body, re.M)
        sections[cid] = {"text": paras[0] if paras else "",
                         "display": [d.strip() for d in disp.group(1).split(", ")] if disp else None}
    return sections


def main(out_path, claims_path="claims.json", md_path="CLAIMS.md"):
    with open(os.path.join(PKG, claims_path)) as f:
        claims = json.load(f)["claims"]
    with open(os.path.join(PKG, md_path)) as f:
        md = parse_md(f.read())
    cache = {}
    report = {"claims_file": claims_path, "claims_md": md_path, "claims": [], "problems": []}
    for c in claims:
        cid = c["id"]
        entry = {"id": cid, "values": []}
        sec = md.get(cid)
        if sec is None:
            report["problems"].append(f"{cid}: no section in {md_path}")
        else:
            if sec["text"] != c["text"]:
                report["problems"].append(f"{cid}: CLAIMS.md text differs from claims.json")
            if sec["display"] is not None and sec["display"] != c["display_values"]:
                report["problems"].append(f"{cid}: CLAIMS.md display list differs from claims.json")
        resolved = []
        for ref in c.get("evidence", []):
            if "#" not in ref and not ref.endswith(".json"):
                if not os.path.exists(os.path.join(PKG, ref)):
                    report["problems"].append(f"{cid}: evidence file missing: {ref}")
                entry.setdefault("non_json_evidence", []).append(ref)
                continue
            try:
                resolved.append(load_pointer(ref, cache))
            except (KeyError, IndexError, ValueError, FileNotFoundError, json.JSONDecodeError) as exc:
                report["problems"].append(f"{cid}: evidence pointer does not resolve: {ref} ({type(exc).__name__})")
        candidates = []
        for node in resolved:
            numbers_under(node, candidates)
        sources = c.get("display_sources")
        if sources is not None and len(sources) != len(c["display_values"]):
            report["problems"].append(f"{cid}: display_sources has {len(sources)} entries for {len(c['display_values'])} values")
            sources = None
        for i, value in enumerate(c["display_values"]):
            item = {"value": value, "in_text": value in c["text"]}
            if not item["in_text"]:
                report["problems"].append(f"{cid}: display value {value!r} not in claim text")
            if sources is not None:
                src = sources[i]
                if "structural" in src:
                    item["status"] = "structural"
                    item["reason"] = src["structural"]
                else:
                    try:
                        if "pointers" in src:
                            raw = derive([load_pointer(p, cache) for p in src["pointers"]], src["op"])
                        else:
                            raw = load_pointer(src["pointer"], cache)
                        shown = fmt(raw, src["format"])
                        item.update({"status": "traced (exact)" if shown == value else "MISMATCH", "reread": shown})
                    except (KeyError, IndexError, ValueError, TypeError, ZeroDivisionError, FileNotFoundError) as exc:
                        item.update({"status": "MISMATCH", "reread": f"error: {type(exc).__name__}"})
            elif NUM.match(value):
                item["status"] = "traced (search)" if matches(value, candidates) else "UNTRACED"
            else:
                item["status"] = "UNTRACED"
            if item["status"] in ("MISMATCH", "UNTRACED"):
                report["problems"].append(f"{cid}: {value!r} {item['status']}" + (f" (re-read {item['reread']})" if "reread" in item else ""))
            entry["values"].append(item)
        report["claims"].append(entry)
    statuses = [v["status"] for e in report["claims"] for v in e["values"]]
    report["counts"] = {s: statuses.count(s) for s in sorted(set(statuses))}
    report["passed"] = not report["problems"]
    with open(os.path.join(PKG, out_path), "x") as f:
        json.dump(report, f, indent=1)
        f.write("\n")
    print(json.dumps({"passed": report["passed"], "counts": report["counts"], "problems": len(report["problems"])}))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3, 4):
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    sys.exit(main(*sys.argv[1:]))
