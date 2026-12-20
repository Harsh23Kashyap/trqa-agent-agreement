"""Chance-collision null, strata, matched coverage and cluster bootstrap for cross-agent agreement (AMENDMENT-1).

Every bootstrap statistic is computed from per-query arrays and a matrix of weights with one row per resample
(entry = how many times the query was drawn), so the query-level and the cluster-level bootstrap share one path.
"""
import numpy as np
from scipy import sparse

BIN_NAMES = ("unparsed", "int_0", "int_1_9", "int_10_100", "int_101_999", "int_1000_9999", "int_10000_plus",
             "int_negative", "frac_below_1", "frac_1_to_100", "frac_100_plus")
STRATA = {"small_integer_0_to_100": (1, 2, 3), "other_parsed": (4, 5, 6, 7, 8, 9, 10), "unparsed": (0,)}


def magnitude_bin(x):
    if x is None:
        return 0
    if float(x).is_integer():
        if x < 0:
            return 7
        if x == 0:
            return 1
        if x <= 9:
            return 2
        if x <= 100:
            return 3
        if x <= 999:
            return 4
        if x <= 9999:
            return 5
        return 6
    a = abs(x)
    if a < 1:
        return 8
    if a < 100:
        return 9
    return 10


def encode(values_lists):
    """Integer codes shared across runs for canonical values; None becomes -1."""
    table = {}
    out = []
    for vals in values_lists:
        codes = np.empty(len(vals), dtype=np.int64)
        for i, v in enumerate(vals):
            codes[i] = -1 if v is None else table.setdefault(v, len(table))
        out.append(codes)
    return out, len(table)


def query_weights(n, resamples, seed):
    """Multiplicities drawn exactly as trqa_score.bootstrap draws indices, so a seed gives the same resamples."""
    rng = np.random.default_rng(seed)
    w = np.empty((resamples, n))
    for r in range(resamples):
        w[r] = np.bincount(rng.integers(0, n, n), minlength=n)
    return w


def cluster_weights(cluster_ids, resamples, seed):
    _, inv = np.unique(np.asarray(cluster_ids), return_inverse=True)
    g = int(inv.max()) + 1
    rng = np.random.default_rng(seed)
    w = np.empty((resamples, len(inv)))
    for r in range(resamples):
        w[r] = np.bincount(rng.integers(0, g, g), minlength=g)[inv]
    return w


def onehot(cols, width):
    """Sparse n x width indicator; a negative column leaves the row empty."""
    cols = np.asarray(cols)
    rows = np.nonzero(cols >= 0)[0]
    return sparse.csr_matrix((np.ones(len(rows)), (rows, cols[rows])), shape=(len(cols), width))


def weighted_sums(w, mat):
    """w (R x n) times a sparse n x K matrix, as a dense R x K array."""
    return np.asarray((mat.T @ w.T).T)


def level_counts(w, level, label, mask, levels):
    """Weighted positives and negatives at each score level, arrays (R, levels); level is an int array."""
    cols = np.where(mask, level * 2 + label.astype(int), -1)
    s = weighted_sums(w, onehot(cols, levels * 2)).reshape(len(w), levels, 2)
    return s[:, :, 1], s[:, :, 0]


def auroc_from_counts(pos, neg):
    below = np.cumsum(neg, axis=1) - neg
    num = (pos * (below + 0.5 * neg)).sum(axis=1)
    den = pos.sum(axis=1) * neg.sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(den > 0, num / den, np.nan)


def to_levels(score):
    """Dense ranks 0..L-1 of a score, and L."""
    uniq, inv = np.unique(np.asarray(score, dtype=float), return_inverse=True)
    return inv.astype(np.int64), len(uniq)


def null_probs(w, tcode, bins, peer_codes, ncodes):
    """P(k_null = 0, 1, 2) for every query, shape (R, n, 3).

    Under the null, the peers' answers for query i are those of another query j drawn with weight w_j from the
    same magnitude bin as i's target answer (leave-one-out), so collisions follow answer popularity inside the bin.
    """
    nbins = len(BIN_NAMES)

    def key(code):
        return np.where(code >= 0, bins * (ncodes + 1) + code, -1)

    tkey = key(tcode)
    o1, o2 = peer_codes
    k1, k2 = key(o1), key(o2)
    kb = np.where((o1 == o2) & (o1 >= 0), k1, -1)
    present = np.unique(tkey[tkey >= 0])
    if len(present) == 0:
        present = np.array([-2])

    def column(keys):
        at = np.clip(np.searchsorted(present, keys), 0, len(present) - 1)
        return np.where((keys >= 0) & (present[at] == keys), at, -1)

    tcol = column(tkey)
    safe = np.where(tcol >= 0, tcol, 0)

    def loo_count(okey):
        cw = weighted_sums(w, onehot(column(okey), len(present)))[:, safe]
        return cw - w * ((okey == tkey) & (tkey >= 0))[None, :]

    c1, c2, cb = loo_count(k1), loo_count(k2), loo_count(kb)
    tot = weighted_sums(w, onehot(bins, nbins))[:, bins] - w
    p = np.zeros(w.shape + (3,))
    ok = (tkey >= 0)[None, :] & (tot > 0)
    with np.errstate(invalid="ignore", divide="ignore"):
        p2 = np.where(ok, cb / tot, 0.0)
        p1 = np.where(ok, (c1 + c2 - 2 * cb) / tot, 0.0)
    p[:, :, 2] = p2
    p[:, :, 1] = p1
    p[:, :, 0] = 1.0 - p1 - p2
    return p


def expected_null_auroc(w, p, label, mask):
    """AUROC of k_null averaged over independent null draws, given null probabilities p (R, n, 3)."""
    wpos = w * (label & mask)[None, :]
    wneg = w * (~label & mask)[None, :]
    h = np.einsum("rn,rnm->rm", wneg, p)
    g = np.cumsum(h, axis=1) - h
    num = np.einsum("rn,rnm,rm->r", wpos, p, g + 0.5 * h)
    den = wpos.sum(axis=1) * wneg.sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(den > 0, num / den, np.nan)


def within_value(w, level, label, vcode, mask, levels, nvalues):
    """Concordance over (correct, wrong) pairs whose target answers are the same value; returns (stat, pairs)."""
    cols = np.where(mask & (vcode >= 0), (vcode * levels + level) * 2 + label.astype(int), -1)
    s = weighted_sums(w, onehot(cols, nvalues * levels * 2)).reshape(len(w), nvalues, levels, 2)
    pos, neg = s[..., 1], s[..., 0]
    below = np.cumsum(neg, axis=2) - neg
    num = (pos * (below + 0.5 * neg)).sum(axis=(1, 2))
    den = (pos.sum(axis=2) * neg.sum(axis=2)).sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(den > 0, num / den, np.nan), den


def topm_accuracy(pos, neg, frac):
    """Expected accuracy of the top frac of queries by score, ties at the cut broken at random."""
    tot = pos + neg
    m = frac * tot.sum(axis=1)
    correct = np.zeros(len(m))
    taken = np.zeros(len(m))
    for lev in reversed(range(pos.shape[1])):
        take = np.minimum(np.clip(m - taken, 0, None), tot[:, lev])
        with np.errstate(invalid="ignore", divide="ignore"):
            rate = np.where(tot[:, lev] > 0, pos[:, lev] / tot[:, lev], 0.0)
        correct += take * rate
        taken += take
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(m > 0, correct / m, np.nan)


def popularity(tcode, peer_codes):
    """Leave-one-out share of peer answers on other queries that equal the target answer (0 when unparsed)."""
    n = len(tcode)
    width = int(max(tcode.max(), max(o.max() for o in peer_codes))) + 1
    counts = np.zeros(width)
    for o in peer_codes:
        counts += np.bincount(o[o >= 0], minlength=width)
    own = sum((o == tcode) & (tcode >= 0) for o in peer_codes)
    hits = np.where(tcode >= 0, counts[np.where(tcode >= 0, tcode, 0)] - own, 0.0)
    return hits / (len(peer_codes) * (n - 1))


def shuffle_null(tcode, bins, peer_codes, label, masks, permutations, seed):
    """Monte Carlo null: each query takes the peer answers of a random other query in its bin (a random cycle
    inside each bin, so no query keeps its own peers; a query alone in its bin gets k = 0, as in null_probs).
    Returns {mask name: array of null AUROCs}."""
    rng = np.random.default_rng(seed)
    members = [np.nonzero(bins == b)[0] for b in range(len(BIN_NAMES))]
    alone = np.zeros(len(tcode), dtype=bool)
    for idx in members:
        if len(idx) == 1:
            alone[idx] = True
    out = {name: np.empty(permutations) for name in masks}
    o1, o2 = peer_codes
    parsed = (tcode >= 0) & ~alone
    for t in range(permutations):
        donor = np.arange(len(tcode))
        for idx in members:
            if len(idx) > 1:
                order = rng.permutation(idx)
                donor[order] = np.roll(order, -1)
        k = ((o1[donor] == tcode) & parsed).astype(int) + ((o2[donor] == tcode) & parsed).astype(int)
        for name, mask in masks.items():
            pos = np.bincount(k[label & mask], minlength=3)[None, :].astype(float)
            neg = np.bincount(k[~label & mask], minlength=3)[None, :].astype(float)
            out[name][t] = auroc_from_counts(pos, neg)[0]
    return out


def resolve(doc, pointer):
    """Read a JSON pointer such as /a/b/0."""
    node = doc
    for part in pointer.lstrip("/").split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        node = node[int(part)] if isinstance(node, list) else node[part]
    return node


def decide(summary, rule):
    """Apply one pre-registered decision rule to a summary."""
    est = resolve(summary, rule["estimate"])
    lo, hi = resolve(summary, rule["interval"])
    floors = [(f["pointer"], resolve(summary, f["pointer"]), f["min"]) for f in rule.get("floors", [])]
    null = rule["null_value"]
    margin = rule.get("tie_margin")
    if any(v < m for _, v, m in floors):
        outcome = "inconclusive (floor not met)"
    elif lo > null:
        outcome = "supported"
    elif hi < null:
        outcome = "refuted"
    elif margin is not None and null - margin <= lo and hi <= null + margin:
        outcome = "tie"
    else:
        outcome = "inconclusive"
    return {"name": rule["name"], "estimate": est, "interval": [lo, hi], "null_value": null,
            "floors": [{"pointer": p, "value": v, "min": m} for p, v, m in floors], "outcome": outcome}
