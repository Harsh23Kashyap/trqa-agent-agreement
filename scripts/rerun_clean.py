"""Clean rerun: fresh venv, bytecode and pytest caches off, minimal environment, new run name.

Re-runs the tests, the sealed extension (every method and the control), the Wiki1 baseline
replay and the independent validator, then compares against the first run under the
protocol's exact rule and writes results/rerun.json (never overwritten).

Usage: rerun_clean.py <fresh-venv-dir> <run-name> <reference-run-name>
"""
import json
import os
import sys
import time

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(PKG)), "toolkit"))
from prt import integrity  # noqa: E402

EXCLUDED = ["run", "seconds"]


def main(venv, run, ref):
    py = os.path.join(venv, "bin", "python")
    pyc = os.path.join(PKG, "private", f"{run}-pycache-empty")
    os.makedirs(pyc, exist_ok=False)
    env = {"HOME": os.environ.get("HOME", ""), "PATH": f"{venv}/bin:/usr/bin:/bin", "LANG": "en_US.UTF-8",
           "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1", "PYTHONPYCACHEPREFIX": pyc}
    rdir = os.path.join(PKG, "results", "receipts")
    steps = [
        ("tests", [py, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"]),
        ("extension", [py, "-B", "scripts/run_extension.py", run]),
        ("baseline", [py, "-B", "scripts/baseline_rescore.py", f"results/baseline/{run}-wiki1-rescore.json"]),
        ("validation", [py, "-B", "validate/validate_extension.py", run, f"results/{run}-validation.json"]),
    ]
    receipts, commands = {}, []
    for name, cmd in steps:
        rec = integrity.run_with_receipt(cmd, os.path.join(rdir, f"{run}-{name}.json.gz"), cwd=PKG, timeout=1800, env=env,
                                         inputs=[os.path.join(PKG, p) for p in ("PROTOCOL.md", "scripts/run_extension.py", "src/trqa_score.py")])
        receipts[name] = {"returncode": rec["returncode"], "seconds": rec["seconds"], "stdout_tail": rec["stdout"][-400:]}
        commands.append(" ".join(cmd))

    differences, compared = [], []

    def load(p):
        with open(os.path.join(PKG, p), "rb") as f:
            return f.read()

    a = json.loads(load(f"results/extension/{ref}/summary.json"))
    b = json.loads(load(f"results/extension/{run}/summary.json"))
    for key in sorted(set(a) | set(b)):
        if key in EXCLUDED:
            continue
        compared.append(f"results/extension/{run}/summary.json:{key}")
        if a.get(key) != b.get(key):
            differences.append({"field": key, "reference": a.get(key), "rerun": b.get(key)})
    pq = (f"private/runs/{ref}/per_query.jsonl", f"private/runs/{run}/per_query.jsonl")
    compared.append(f"{pq[1]} (bytes, sha256)")
    if integrity.sha256_file(os.path.join(PKG, pq[0])) != integrity.sha256_file(os.path.join(PKG, pq[1])):
        differences.append({"field": pq[1], "detail": "per-query file differs"})
    base = ("results/baseline/wiki1-rescore.json", f"results/baseline/{run}-wiki1-rescore.json")
    compared.append(f"{base[1]} (parsed JSON)")
    if json.loads(load(base[0])) != json.loads(load(base[1])):
        differences.append({"field": base[1], "detail": "baseline replay differs"})
    for name in ("tests", "extension", "baseline", "validation"):
        compared.append(f"exit code of {name}")
        if receipts[name]["returncode"] != 0:
            differences.append({"field": f"exit code of {name}", "rerun": receipts[name]["returncode"]})
    val = json.loads(load(f"results/{run}-validation.json"))
    compared.append(f"results/{run}-validation.json:passed")
    if val.get("passed") is not True:
        differences.append({"field": f"results/{run}-validation.json:passed", "rerun": val.get("passed")})

    record = {
        "label": "clean rerun",
        "environment": (f"fresh venv {os.path.relpath(venv, PKG)} built with UV_NO_CACHE=1 and uv sync --frozen --no-cache "
                        "from environment/uv.lock (CPython 3.13.14, numpy 2.3.5, scipy 1.16.3, pytest 8.4.2); "
                        "bytecode off (-B, PYTHONDONTWRITEBYTECODE, empty PYTHONPYCACHEPREFIX), pytest cache plugin off, "
                        "minimal environment with no credentials, new process per step, new run name"),
        "run": run,
        "reference_run": ref,
        "finished": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "commands": commands,
        "receipts": {k: f"results/receipts/{run}-{k}.json.gz" for k in receipts},
        "step_results": receipts,
        "compared": compared,
        "excluded_fields": EXCLUDED + ["progress.jsonl timestamps", "receipt timings"],
        "tolerances": {"all compared fields": "exact (PROTOCOL.md Rerun tolerance)"},
        "matched": not differences,
        "differences": differences,
    }
    with integrity.open_new(os.path.join(PKG, "results", "rerun.json")) as f:
        json.dump(record, f, indent=1)
        f.write("\n")
    print(json.dumps({"matched": record["matched"], "n_compared": len(compared), "differences": differences}))
    return 0 if record["matched"] else 1


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    sys.exit(main(os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3]))
