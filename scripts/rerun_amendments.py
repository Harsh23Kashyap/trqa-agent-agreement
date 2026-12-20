"""Clean rerun of the two amendment runs: fresh venv, bytecode and pytest caches off, minimal environment, new run names.

Usage:
  rerun_amendments.py run <fresh-venv-dir> <tag>
      tests, then scripts/run_amendment.py wiki2_test a1-wiki2-<tag> and scripts/run_amendment2.py a2-ecommerce-<tag>,
      each in its own process with a receipt; step results go to results/logs/<tag>-steps.json (write-once).
  rerun_amendments.py compare <fresh-venv-dir> <tag>
      runs validate/validate_amendment.py on the rerun outputs (receipt), compares each rerun with its reference run
      under the AMENDMENT-2 exact rule, keeps the 2026-12-09 record as results/rerun.v1.json (byte copy, hash checked)
      and writes results/rerun.json for the fix round.
"""
import json
import os
import shutil
import sys
import time

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(PKG)), "toolkit"))
from prt import integrity  # noqa: E402

PAIRS = [("a1-wiki2", "wiki2_test"), ("a2-ecommerce", "ecommerce_test")]
EXCLUDED = ["run", "seconds"]
INPUTS = ["AMENDMENT-1.md", "AMENDMENT-2.md", "scripts/run_amendment.py", "scripts/run_amendment2.py",
          "src/chance_null.py", "src/trqa_score.py", "environment/uv.lock"]


def clean_env(venv, tag):
    pyc = os.path.join(PKG, "private", f"{tag}-pycache-empty")
    os.makedirs(pyc, exist_ok=True)
    if os.listdir(pyc):
        raise SystemExit(f"{pyc} is not empty")
    return {"HOME": os.environ.get("HOME", ""), "PATH": f"{venv}/bin:/usr/bin:/bin", "LANG": "en_US.UTF-8",
            "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1", "PYTHONPYCACHEPREFIX": pyc}


def step(name, cmd, tag, env):
    rec = integrity.run_with_receipt(cmd, os.path.join(PKG, "results", "receipts", f"{tag}-{name}.json.gz"), cwd=PKG,
                                     timeout=1800, env=env, inputs=[os.path.join(PKG, p) for p in INPUTS])
    return {"command": " ".join(cmd), "returncode": rec["returncode"], "seconds": rec["seconds"],
            "stdout_tail": rec["stdout"][-600:], "stderr_tail": rec["stderr"][-600:]}


def run(venv, tag):
    py = os.path.join(venv, "bin", "python")
    env = clean_env(venv, tag)
    steps = {"tests": step("tests", [py, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"], tag, env),
             "a1": step("a1", [py, "-B", "scripts/run_amendment.py", "wiki2_test", f"a1-wiki2-{tag}"], tag, env),
             "a2": step("a2", [py, "-B", "scripts/run_amendment2.py", f"a2-ecommerce-{tag}"], tag, env)}
    with integrity.open_new(os.path.join(PKG, "results", "logs", f"{tag}-steps.json")) as f:
        json.dump({"tag": tag, "venv": os.path.relpath(venv, PKG), "finished": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                   "steps": steps}, f, indent=1)
        f.write("\n")
    print(json.dumps({k: v["returncode"] for k, v in steps.items()}))
    return 0 if all(v["returncode"] == 0 for v in steps.values()) else 1


def diff_json(a, b, path, out):
    if isinstance(a, dict) and isinstance(b, dict):
        for key in sorted(set(a) | set(b)):
            if key not in a or key not in b:
                out.append({"field": f"{path}/{key}", "detail": "present in one run only"})
            else:
                diff_json(a[key], b[key], f"{path}/{key}", out)
    elif a != b:
        out.append({"field": path, "reference": a, "rerun": b})


def compare(venv, tag):
    py = os.path.join(venv, "bin", "python")
    env = clean_env(venv, tag)
    with open(os.path.join(PKG, "results", "logs", f"{tag}-steps.json")) as f:
        steps = json.load(f)["steps"]
    val_out = f"results/amendment-{tag}-validation.json"
    steps["validation"] = step("validation", [py, "-B", "validate/validate_amendment.py", f"a1-wiki2-{tag}",
                                              f"a2-ecommerce-{tag}", val_out], tag, env)
    differences, compared = [], []
    for ref, _split in PAIRS:
        new = f"{ref}-{tag}"
        with open(os.path.join(PKG, "results", "amendment", ref, "summary.json")) as f:
            a = json.load(f)
        with open(os.path.join(PKG, "results", "amendment", new, "summary.json")) as f:
            b = json.load(f)
        for key in sorted(set(a) | set(b)):
            if key in EXCLUDED:
                continue
            compared.append(f"results/amendment/{new}/summary.json:{key}")
            found = []
            diff_json(a.get(key), b.get(key), key, found)
            differences += [dict(d, run=new) for d in found]
        compared.append(f"results/amendment/{new}/summary.json:run equals {new}")
        if b.get("run") != new:
            differences.append({"field": "run", "rerun": b.get("run")})
        pq = (f"private/runs/{ref}/per_query.jsonl", f"private/runs/{new}/per_query.jsonl")
        compared.append(f"{pq[1]} (bytes, sha256)")
        if integrity.sha256_file(os.path.join(PKG, pq[0])) != integrity.sha256_file(os.path.join(PKG, pq[1])):
            differences.append({"field": pq[1], "detail": "per-query file differs"})
    for name, res in steps.items():
        compared.append(f"exit code of {name}")
        if res["returncode"] != 0:
            differences.append({"field": f"exit code of {name}", "rerun": res["returncode"]})
    with open(os.path.join(PKG, val_out)) as f:
        val = json.load(f)
    compared.append(f"{val_out}:passed")
    if val.get("passed") is not True:
        differences.append({"field": f"{val_out}:passed", "rerun": val.get("passed")})

    old, kept = os.path.join(PKG, "results", "rerun.json"), os.path.join(PKG, "results", "rerun.v1.json")
    if not os.path.exists(kept):
        with open(old, "rb") as src, integrity.open_new(kept, "xb") as dst:
            shutil.copyfileobj(src, dst)
    v1_sha = integrity.sha256_file(kept)
    if os.path.exists(old) and integrity.sha256_file(old) != v1_sha:
        raise SystemExit("results/rerun.json differs from results/rerun.v1.json; refusing to replace it")
    with open(kept) as f:
        v1 = json.load(f)
    for res in steps.values():
        for key in ("command", "stdout_tail", "stderr_tail"):
            res[key] = res[key].replace(PKG + "/", "")
    record = {
        "label": "clean rerun",
        "scope": "fix round: AMENDMENT-1 (a1-wiki2) and AMENDMENT-2 (a2-ecommerce); the 2026-12-09 rerun of the "
                 "sealed extension is kept unchanged in results/rerun.v1.json",
        "environment": (f"fresh venv {os.path.relpath(venv, PKG)} built with UV_NO_CACHE=1 and uv sync --frozen --no-cache "
                        "from environment/uv.lock (CPython 3.13.14, numpy 2.3.5, scipy 1.16.3, pytest 8.4.2); "
                        "bytecode off (-B, PYTHONDONTWRITEBYTECODE, empty PYTHONPYCACHEPREFIX), pytest cache plugin off, "
                        "minimal environment with no credentials, new process per step, new run names"),
        "runs": {ref: f"{ref}-{tag}" for ref, _ in PAIRS},
        "finished": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "commands": [s["command"] for s in steps.values()],
        "receipts": {k: f"results/receipts/{tag}-{k}.json.gz" for k in steps},
        "step_results": steps,
        "compared": compared,
        "excluded_fields": EXCLUDED + ["progress.jsonl timestamps", "receipt timings"],
        "tolerances": {"all compared fields": "exact (AMENDMENT-2 Rerun tolerance)"},
        "v1_record": {"path": "results/rerun.v1.json", "sha256": v1_sha, "matched": v1.get("matched"),
                      "n_compared": len(v1.get("compared", []))},
        "matched_fix_round": not differences,
        "matched": (not differences) and v1.get("matched") is True,
        "differences": differences,
    }
    tmp = os.path.join(PKG, "results", f".rerun-{tag}.json.tmp")
    with integrity.open_new(tmp) as f:
        json.dump(record, f, indent=1)
        f.write("\n")
    os.replace(tmp, old)
    print(json.dumps({"matched": record["matched"], "n_compared": len(compared), "n_differences": len(differences)}))
    return 0 if record["matched"] else 1


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] not in ("run", "compare"):
        sys.exit(__doc__)
    fn = run if sys.argv[1] == "run" else compare
    sys.exit(fn(os.path.abspath(sys.argv[2]), sys.argv[3]))
