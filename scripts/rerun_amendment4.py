"""Clean rerun of AMENDMENT-4 (a4-category): fresh venv, bytecode and pytest caches off, minimal environment, new run name.

Usage:
  rerun_amendment4.py run <fresh-venv-dir> <tag>
      tests, then scripts/run_amendment4.py a4-category-<tag>, each in its own process with a receipt;
      step results go to results/logs/a4-<tag>-steps.json (write-once).
  rerun_amendment4.py compare <fresh-venv-dir> <tag>
      runs validate/validate_amendment4.py on the rerun output (receipt), compares the rerun with a4-category under
      the AMENDMENT-4 exact rule, keeps the fix-round-2 record as results/rerun.v3.json (byte copy, hash checked) and
      writes results/rerun.json for the final pass.
"""
import json
import os
import shutil
import sys
import time

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(PKG)), "toolkit"))
from prt import integrity  # noqa: E402

REF = "a4-category"
EXCLUDED = ["run", "seconds"]
INPUTS = ["AMENDMENT-4.md", "scripts/run_amendment4.py", "scripts/run_amendment3.py", "scripts/run_amendment2.py",
          "scripts/run_amendment.py", "src/chance_null.py", "src/trqa_score.py",
          "environment/amendment-4-decisions.json", "environment/table5-printed.json", "environment/uv.lock"]


def clean_env(venv, tag):
    pyc = os.path.join(PKG, "private", f"a4-{tag}-pycache-empty")
    os.makedirs(pyc, exist_ok=True)
    if os.listdir(pyc):
        raise SystemExit(f"{pyc} is not empty")
    return {"HOME": os.environ.get("HOME", ""), "PATH": f"{venv}/bin:/usr/bin:/bin", "LANG": "en_US.UTF-8",
            "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1", "PYTHONPYCACHEPREFIX": pyc}


def step(name, cmd, tag, env):
    rec = integrity.run_with_receipt(cmd, os.path.join(PKG, "results", "receipts", f"a4-{tag}-{name}.json.gz"), cwd=PKG,
                                     timeout=3600, env=env, inputs=[os.path.join(PKG, p) for p in INPUTS])
    return {"command": " ".join(cmd).replace(PKG + "/", ""), "returncode": rec["returncode"], "seconds": rec["seconds"],
            "stdout_tail": rec["stdout"][-600:].replace(PKG + "/", ""), "stderr_tail": rec["stderr"][-600:].replace(PKG + "/", "")}


def run(venv, tag):
    py = os.path.join(venv, "bin", "python")
    env = clean_env(venv, tag)
    steps = {"tests": step("tests", [py, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"], tag, env),
             "a4": step("a4", [py, "-B", "scripts/run_amendment4.py", f"{REF}-{tag}"], tag, env)}
    with integrity.open_new(os.path.join(PKG, "results", "logs", f"a4-{tag}-steps.json")) as f:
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
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            diff_json(x, y, f"{path}/{i}", out)
    elif a != b:
        out.append({"field": path, "reference": a, "rerun": b})


def compare(venv, tag):
    py = os.path.join(venv, "bin", "python")
    env = clean_env(venv, tag)
    with open(os.path.join(PKG, "results", "logs", f"a4-{tag}-steps.json")) as f:
        steps = json.load(f)["steps"]
    new = f"{REF}-{tag}"
    val_out = f"results/amendment-4-{tag}-validation.json"
    steps["validation"] = step("validation", [py, "-B", "validate/validate_amendment4.py", new, val_out], tag, env)
    with open(os.path.join(PKG, "results", "amendment", REF, "summary.json")) as f:
        a = json.load(f)
    with open(os.path.join(PKG, "results", "amendment", new, "summary.json")) as f:
        b = json.load(f)
    differences, compared = [], []
    for key in sorted(set(a) | set(b)):
        if key in EXCLUDED:
            continue
        compared.append(f"results/amendment/{new}/summary.json:{key}")
        found = []
        diff_json(a.get(key), b.get(key), key, found)
        differences += found
    compared.append(f"results/amendment/{new}/summary.json:run equals {new}")
    if b.get("run") != new:
        differences.append({"field": "run", "rerun": b.get("run")})
    for name, res in steps.items():
        compared.append(f"exit code of {name}")
        if res["returncode"] != 0:
            differences.append({"field": f"exit code of {name}", "rerun": res["returncode"]})
    with open(os.path.join(PKG, val_out)) as f:
        val = json.load(f)
    compared.append(f"{val_out}:passed")
    if val.get("passed") is not True:
        differences.append({"field": f"{val_out}:passed", "rerun": val.get("passed")})

    old, kept = os.path.join(PKG, "results", "rerun.json"), os.path.join(PKG, "results", "rerun.v3.json")
    if not os.path.exists(kept):
        with open(old, "rb") as src, integrity.open_new(kept, "xb") as dst:
            shutil.copyfileobj(src, dst)
    v3_sha = integrity.sha256_file(kept)
    if integrity.sha256_file(old) != v3_sha:
        raise SystemExit("results/rerun.json differs from results/rerun.v3.json; refusing to replace it")
    with open(kept) as f:
        v3 = json.load(f)
    record = {
        "label": "clean rerun",
        "scope": "final pass: AMENDMENT-4 (a4-category); the fix-round-2 rerun of AMENDMENT-3 is kept unchanged in "
                 "results/rerun.v3.json, the fix-round-1 rerun of AMENDMENT-1 and AMENDMENT-2 in results/rerun.v2.json "
                 "and the 2026-12-09 rerun of the sealed extension in results/rerun.v1.json",
        "environment": (f"fresh venv {os.path.relpath(venv, PKG)} built with UV_NO_CACHE=1 and uv sync --frozen --no-cache "
                        "from environment/uv.lock; bytecode off (-B, PYTHONDONTWRITEBYTECODE, empty PYTHONPYCACHEPREFIX), "
                        "pytest cache plugin off, minimal environment with no credentials, new process per step, new run name"),
        "runs": {REF: new},
        "finished": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "commands": [s["command"] for s in steps.values()],
        "receipts": {k: f"results/receipts/a4-{tag}-{k}.json.gz" for k in steps},
        "step_results": steps,
        "compared": compared,
        "excluded_fields": EXCLUDED + ["progress.jsonl timestamps", "receipt timings"],
        "tolerances": {"all compared fields": "exact (AMENDMENT-4 Rerun tolerance)"},
        "earlier_records": {
            "v3": {"path": "results/rerun.v3.json", "sha256": v3_sha, "matched": v3.get("matched"),
                   "n_compared": len(v3.get("compared", []))},
            **{k: v for k, v in (v3.get("earlier_records") or {}).items()},
        },
        "matched_final_pass": not differences,
        "matched": (not differences) and v3.get("matched") is True,
        "differences": differences,
    }
    tmp = os.path.join(PKG, "results", f".rerun-a4-{tag}.json.tmp")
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
