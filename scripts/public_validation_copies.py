"""Write the public copies of the two AMENDMENT-4 validation records.

The recorded validation files list the raw text of the agent outputs classed as numbers in words. The TRQA paper asks
readers not to reveal benchmark examples, so the public release carries a copy in which each of those lists is replaced
by its length, its number of distinct entries and the sha256 of its canonical JSON. Every other field is copied
unchanged, so claim pointers into the copy resolve to the same values as in the full record. The full records stay in
the package and are left out of PUBLIC_RELEASE by deployment/PUBLIC_ALLOWLIST.txt.

Run from the package root:
    python3 -B scripts/public_validation_copies.py           # write the copies
    python3 -B scripts/public_validation_copies.py --check   # exit 1 if a copy is missing or differs from a fresh build
"""
import copy
import hashlib
import json
import os
import sys

PAIRS = [("results/amendment-4-validation.json", "results/amendment-4-validation.public.json"),
         ("results/amendment-4-rerun-validation.json", "results/amendment-4-rerun-validation.public.json")]
LIST_KEY = "number_in_words_outputs_full_list"
NOTE = ("Raw output text withheld from the public release (TRQA asks readers not to reveal benchmark examples). "
        "Each list is replaced by its length, its number of distinct entries and the sha256 of "
        "json.dumps(list, ensure_ascii=False, sort_keys=True, separators=(',', ':')) in UTF-8. "
        "The full record is in the private handoff.")


def list_digest(items):
    canon = json.dumps(items, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canon).hexdigest()


def public_copy(src):
    with open(src, "rb") as f:
        raw = f.read()
    record = json.loads(raw)
    out = copy.deepcopy(record)
    lists = out["recomputed"][LIST_KEY]
    out["recomputed"][LIST_KEY] = {
        split: {"n_outputs": len(items), "n_distinct": len(set(items)), "sha256": list_digest(items)}
        for split, items in lists.items()}
    out["recomputed"][LIST_KEY]["note"] = NOTE
    out["public_copy_of"] = {"record": src, "sha256": hashlib.sha256(raw).hexdigest(), "replaced": f"/recomputed/{LIST_KEY}"}
    # everything but the replaced list must be unchanged
    a, b = copy.deepcopy(record), copy.deepcopy(out)
    del a["recomputed"][LIST_KEY], b["recomputed"][LIST_KEY], b["public_copy_of"]
    assert a == b, "public copy differs from the record outside the replaced list"
    return json.dumps(out, indent=1, ensure_ascii=False) + "\n"


def main(argv):
    check = "--check" in argv
    bad = 0
    for src, dst in PAIRS:
        text = public_copy(src)
        if check:
            same = os.path.exists(dst) and open(dst, encoding="utf-8").read() == text
            print(("ok  " if same else "FAIL"), dst)
            bad += not same
        else:
            with open(dst, "w", encoding="utf-8") as f:
                f.write(text)
            print("wrote", dst)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
