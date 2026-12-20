// Drawing from data.json: the agreement ledgers, the Table 5 cells, the forest plots, the tables and the claim lists.
import type { Claim, LedgerRow, Score, StudyData } from "./data";

const SVG = "http://www.w3.org/2000/svg";
const COLUMNS = 60;
const CELL = 7;
const GAP = 2;

const ROW_NAMES: Record<Score, Record<number, string>> = {
  agreement: { 2: "Both other agents agree", 1: "One other agent agrees", 0: "Neither agrees" },
  control: { 2: "Both same-model runs agree", 1: "One same-model run agrees", 0: "Neither agrees" },
};

function el<K extends keyof HTMLElementTagNameMap>(tag: K, cls?: string, text?: string): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined) node.textContent = text;
  return node;
}

function svg(tag: string, attrs: Record<string, string | number>): SVGElement {
  const node = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
  return node;
}

// One path per fill instead of one rect per question: the ledgers hold about 5,000 cells in all
function cellPath(from: number, to: number, cols: number, cell: number, gap: number, r: number): string {
  const side = cell - 2 * r;
  let d = "";
  for (let i = from; i < to; i++) {
    const x = (i % cols) * (cell + gap), y = Math.floor(i / cols) * (cell + gap);
    d += `M${x + r} ${y}h${side}a${r} ${r} 0 0 1 ${r} ${r}v${side}a${r} ${r} 0 0 1 -${r} ${r}h-${side}a${r} ${r} 0 0 1 -${r} -${r}v-${side}a${r} ${r} 0 0 1 ${r} -${r}z`;
  }
  return d;
}

function cells(row: LedgerRow): SVGElement {
  const lines = Math.ceil(row.total / COLUMNS);
  const width = COLUMNS * (CELL + GAP) - GAP;
  const height = lines * (CELL + GAP) - GAP;
  const root = svg("svg", { viewBox: `0 0 ${width} ${height}`, class: "ledger__cells", "aria-hidden": "true", focusable: "false" });
  root.append(svg("path", { d: cellPath(0, row.correct, COLUMNS, CELL, GAP, 1.5), class: "r" }));
  root.append(svg("path", { d: cellPath(row.correct, row.total, COLUMNS, CELL, GAP, 1.5), class: "c" }));
  return root;
}

function ledgerLabel(data: StudyData, score: Score, t?: number): string {
  const rows = data.ledger[score].map((row) => {
    const [right, total, share] = row.shown;
    const state = t === undefined ? "" : Number(row.k) >= t ? ", answered" : ", to the fallback";
    return `${ROW_NAMES[score][row.k]}: right on ${right} of ${total} (${share})${state}`;
  });
  return `${score === "agreement" ? "Agreement" : "Control"} ledger, one cell per question, Search-o1's right answers filled. ${rows.join("; ")}.`;
}

export function drawLedger(host: HTMLElement, data: StudyData, score: Score): void {
  host.replaceChildren();
  host.setAttribute("role", "img");
  host.setAttribute("aria-label", ledgerLabel(data, score));
  for (const row of data.ledger[score]) {
    const block = el("div", "ledger__row");
    block.dataset.k = String(row.k);
    const [right, total, share] = row.shown;
    const label = el("p", "ledger__label");
    label.dataset.claim = row.claim;
    const name = el("b", undefined, ROW_NAMES[score][row.k]);
    label.append(name, document.createTextNode(`: right on ${right} of ${total} (${share})`));
    const tag = el("span", "ledger__tag");
    label.append(document.createTextNode(" "), tag);
    block.append(label, cells(row));
    host.append(block);
  }
}

export function markThreshold(host: HTMLElement, t: number, data?: StudyData): void {
  if (data) host.setAttribute("aria-label", ledgerLabel(data, host.dataset.score as Score, t));
  host.querySelectorAll<HTMLElement>(".ledger__row").forEach((row) => {
    const out = Number(row.dataset.k) < t;
    row.classList.toggle("is-out", out);
    const tag = row.querySelector(".ledger__tag");
    if (tag) tag.textContent = out ? "(to the fallback)" : "(answered)";
  });
}

// The ledger as one SVG figure (labels drawn in it), for places where the page shows it as a picture
export function drawLedgerSvg(host: HTMLElement, rows: { label: string; right: number; total: number; series?: "a" | "c"; labelOutside?: boolean }[], cols: number, title: string): void {
  // Row labels are HTML, so they grow with the reader's text size; only the cells are drawn.
  const css = (n: string, f: string) => getComputedStyle(document.documentElement).getPropertyValue(n).trim() || f;
  const madder = css("--madder", "#8f6178"), slate = css("--slate", "#426481"), blank = css("--blank", "#d9dcd7");
  const cell = 12, gap = 3, W = cols * (cell + gap) - gap;
  const inline = rows.some((r) => r.label && !r.labelOutside);
  const blocks = rows.map((r) => {
    const block = el("div", "ledger-svg__row");
    if (r.label && !r.labelOutside) block.append(el("p", "ledger-svg__label", r.label));
    const H = Math.ceil(r.total / cols) * (cell + gap) - gap;
    const attrs: Record<string, string | number> = { viewBox: `0 0 ${W} ${H}`, class: "ledger-svg" };
    if (inline) { attrs["aria-hidden"] = "true"; attrs.focusable = "false"; } else { attrs.role = "img"; attrs["aria-label"] = `${title}. ${r.label}.`; }
    const root = svg("svg", attrs);
    root.append(svg("path", { d: cellPath(0, r.right, cols, cell, gap, 2), fill: r.series === "c" ? slate : madder }));
    root.append(svg("path", { d: cellPath(r.right, r.total, cols, cell, gap, 2), fill: blank }));
    block.append(root);
    return block;
  });
  if (inline) { host.setAttribute("role", "group"); host.setAttribute("aria-label", title); }
  host.replaceChildren(...blocks);
}

// Table 5 as cells: one square per printed cell, a tick where our re-score matches it to 2 decimals, a madder
// outline with both values where it differs
export function drawMatchGrid(host: HTMLElement, data: StudyData, split: "wiki1" | "wiki2"): void {
  const css = (n: string, f: string) => getComputedStyle(document.documentElement).getPropertyValue(n).trim() || f;
  const ink = css("--ink", "#1d2126"), muted = css("--graphite", "#474d54"), madder = css("--madder", "#8f6178");
  const blank = css("--blank", "#d9dcd7"), sheet = css("--sheet", "#fbfbf8");
  const heads = ["Exact", "Soft 10", "Soft 20", "Soft 50", "Soft 90"];
  const colW = 104, rowH = 60, x0 = 96, W = x0 + 5 * colW, H = 40 + 3 * rowH;
  const off = new Map(split === "wiki2" ? data.paper_wiki2.flatMap((r) => r.off.map((c) => [`${r.agent}|${c.col}`, c] as const)) : []);
  const agents = data.paper_wiki1.map((r) => r.agent);
  const total = agents.length * heads.length;
  const differing = split === "wiki2" ? data.paper_wiki2.flatMap((r) => r.off.map((c) => `${r.agent} ${heads[c.col]}: ${c.ours} against the printed ${c.printed}`)) : [];
  const label = split === "wiki1"
    ? `Table 5 cells for TRQA-Wiki1: all ${total} of ${total} re-scored cells match the printed values.`
    : `Table 5 cells for TRQA-Wiki2: ${total - differing.length} of ${total} match; the other ${differing.length} differ by 0.01: ${differing.join("; ")}.`;
  const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": label, class: "match-grid" });
  const text = (x: number, y: number, t: string, o: Record<string, string | number> = {}) => {
    const n = svg("text", { x, y, "font-size": 14, fill: ink, ...o }); n.textContent = t; root.append(n);
  };
  heads.forEach((h, i) => text(x0 + i * colW + (colW - 8) / 2, 20, h, { "text-anchor": "middle", "font-size": 13, fill: muted }));
  agents.forEach((agent, r) => {
    const y = 36 + r * rowH;
    text(0, y + 30, agent, { "font-size": 14 });
    for (let c = 0; c < heads.length; c++) {
      const cell = off.get(`${agent}|${c}`);
      const cx = x0 + c * colW, w = colW - 8, h = rowH - 8;
      root.append(svg("rect", { x: cx, y, width: w, height: h, rx: 6, fill: cell ? sheet : blank, stroke: cell ? madder : "none", "stroke-width": cell ? 2 : 0 }));
      if (cell) {
        text(cx + w / 2, y + 22, cell.ours, { "text-anchor": "middle", "font-size": 14, fill: madder, "font-weight": 600 });
        text(cx + w / 2, y + 40, `printed ${cell.printed}`, { "text-anchor": "middle", "font-size": 11, fill: muted });
      } else {
        root.append(svg("path", { d: `M${cx + w / 2 - 10} ${y + h / 2} l6 6 l12 -13`, stroke: ink, "stroke-width": 2, fill: "none", "stroke-linecap": "round", "stroke-linejoin": "round" }));
      }
    }
  });
  host.replaceChildren(root);
}

export function claimItem(c: Claim, withPointers = true): HTMLLIElement {
  const li = el("li");
  li.append(el("span", "claim-id", c.id), document.createTextNode(c.text + " "), el("span", "claim-label", `(${c.label})`));
  if (withPointers) li.append(el("code", "claim-pointer", c.evidence.join(", ")));
  return li;
}

export function drawChecks(host: HTMLElement, data: StudyData): void {
  const v = data.validation, a = v.amendment, a3 = v.amendment3;
  // one row per validator, one cell per check; the planted corruptions it rejected are counted in the label
  const rows: [string, number, number][] = [
    [`Sealed run: ${v.n_checks - v.n_failed} of ${v.n_checks} checks passed, ${v.corruptions_rejected} of ${v.corruptions} corruptions rejected`, v.n_checks - v.n_failed, v.n_checks],
    [`First two amendments: ${a.checks_passed} of ${a.n_checks} checks passed, ${a.corruptions_rejected} of ${a.corruptions} corruptions rejected`, a.checks_passed, a.n_checks],
    [`Third amendment: ${a3.checks_passed} of ${a3.checks} checks passed, ${a3.corruptions_rejected} of ${a3.corruptions} corruptions rejected`, Number(a3.checks_passed), a3.n_checks],
    [`Fourth amendment: ${v.amendment4.checks_passed} of ${v.amendment4.checks} checks passed, ${v.amendment4.corruptions_rejected} of ${v.amendment4.corruptions} corruptions rejected`, Number(v.amendment4.checks_passed), v.amendment4.n_checks],
  ];
  host.replaceChildren(...rows.map(([label, right, total]) => {
    const block = el("div", "ledger__row");
    block.append(el("p", "ledger__label", label), cells({ k: 0, correct: right, total, claim: "C19", shown: ["", "", ""] }));
    return block;
  }));
}

// A forest plot in HTML: labels and values are text, so they wrap and grow with the reader's text size; only the
// track is drawn. tone a = agreement or supported, c = control, d = a difference, open = not supported.
export interface ForestRow { label: string; text: string; raw: [number, number, number]; tone: "a" | "c" | "d" | "open"; claim?: string }

export function forest(rows: ForestRow[], domain: [number, number], ref: number | null, refLabel: string, ticks: number[], title?: string, tickSuffix = ""): HTMLElement {
  const pct = (v: number) => `${(((Math.min(Math.max(v, domain[0]), domain[1]) - domain[0]) / (domain[1] - domain[0])) * 100).toFixed(2)}%`;
  const box = el("div", "forest__block");
  box.append(el("p", "forest__title", ref === null ? (title ?? "") : title ? `${title}; dashed line at ${refLabel}` : `Dashed line at ${refLabel}`));
  for (const r of rows) {
    const row = el("div", `forest__row tone-${r.tone}`);
    if (r.claim) row.dataset.claim = r.claim;
    const label = el("p", "forest__label");
    label.append(el("span", "forest__name", r.label), document.createTextNode(" "), el("span", "forest__value", r.text));
    const track = el("div", "forest__track");
    track.setAttribute("aria-hidden", "true");
    const bar = el("span", "forest__bar"); bar.style.left = pct(r.raw[1]); bar.style.width = `calc(${pct(r.raw[2])} - ${pct(r.raw[1])})`;
    const dot = el("span", "forest__dot"); dot.style.left = pct(r.raw[0]);
    if (ref !== null) { const refLine = el("span", "forest__ref"); refLine.style.left = pct(ref); track.append(refLine); }
    track.append(bar, dot);
    row.append(label, track);
    box.append(row);
  }
  const axis = el("div", "forest__axis");
  axis.setAttribute("aria-hidden", "true");
  for (const t of ticks) { const tick = el("span", "forest__tick", `${t}${tickSuffix}`); tick.style.left = pct(t); axis.append(tick); }
  box.append(axis);
  return box;
}

const SUPPORTED = (o: string) => o === "supported";
const iv = (x: { value: string; lo: string; hi: string }) => `${x.value} (${x.lo} to ${x.hi})`;

export function fillDecisions(tbody: HTMLElement, data: StudyData): void {
  const order = ["P1", "S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8"];
  const by = new Map(data.ecommerce.decisions.map((d) => [d.id, d]));
  tbody.replaceChildren(...order.map((id) => by.get(id)).filter(Boolean).map((d) => {
    const tr = el("tr");
    tr.dataset.claim = d!.claim;
    const th = el("th", undefined, `${d!.id} ${d!.label}`);
    th.scope = "row";
    const est = el("td", undefined, d!.value ?? "floor not met");
    if (d!.value) est.dataset.label = "Estimate";
    const ci = el("td", undefined, d!.lo ? `${d!.lo} to ${d!.hi}` : "");
    if (d!.lo) ci.dataset.label = "interval";
    tr.append(th, est, ci, el("td", SUPPORTED(d!.outcome) ? "outcome outcome--yes" : "outcome", d!.outcome));
    return tr;
  }));
}

export function drawWiki2Forest(host: HTMLElement, data: StudyData): void {
  const { agreement, control, diff } = data.auroc;
  host.replaceChildren(
    forest([
      { label: "Other agents agree (k)", text: iv(agreement), raw: agreement.raw, tone: "a", claim: agreement.claim },
      { label: "Same-model runs agree (c), the control", text: iv(control), raw: control.raw, tone: "c", claim: control.claim },
    ], [0.4, 0.9], 0.5, "0.5 (chance)", [0.4, 0.5, 0.6, 0.7, 0.8, 0.9], "AUROC"),
    forest([{ label: "Difference, k minus c", text: iv(diff), raw: diff.raw, tone: "d", claim: diff.claim }], [-0.1, 0.4], 0, "0 (no difference)", [-0.1, 0, 0.1, 0.2, 0.3, 0.4], "Paired difference"),
  );
}

export function drawExploreForest(host: HTMLElement, excessHost: HTMLElement, data: StudyData): void {
  const a = data.wiki2_amendment;
  const names: Record<string, string> = { small_integer_0_to_100: "Small integers, 0 to 100", other_parsed: "Other parsed answers" };
  host.replaceChildren(
    forest([
      { label: "Observed, all questions", text: iv(data.auroc.agreement), raw: data.auroc.agreement.raw, tone: "a", claim: data.auroc.agreement.claim },
      { label: "Under the chance null", text: iv(a.null), raw: a.null.raw, tone: "open", claim: a.null.claim },
      ...a.strata.map((s) => ({ label: `Observed, ${(names[s.name] ?? s.name).toLowerCase()}`, text: iv(s.auroc), raw: s.auroc.raw, tone: "a" as const, claim: s.auroc.claim })),
    ], [0.4, 0.9], 0.5, "0.5 (chance)", [0.4, 0.5, 0.6, 0.7, 0.8, 0.9], "AUROC of k"));
  excessHost.replaceChildren(
    forest([
      { label: "All questions", text: iv(a.excess), raw: a.excess.raw, tone: "d", claim: a.excess.claim },
      ...a.strata.map((s) => ({ label: `${names[s.name] ?? s.name}, ${s.shown[0]} questions`, text: iv(s.excess), raw: s.excess.raw, tone: "d" as const, claim: s.excess.claim })),
    ], [-0.1, 0.4], 0, "0 (no excess)", [-0.1, 0, 0.1, 0.2, 0.3, 0.4], "Excess over the null"),
  );
}

// Table 5 on Wiki2 read two ways: exact match over all questions (a dot) and among outputs that hold a number (a
// dot with its Clopper-Pearson interval), then the two paired differences against 0
export function drawParseForest(host: HTMLElement, diffHost: HTMLElement, data: StudyData): void {
  const t = data.parse_table5;
  host.replaceChildren(forest(t.rows.flatMap((r) => [
    { label: `${r.agent}, among ${r.parsed.n} outputs that hold a number`, text: `${r.parsed.rate} (${r.parsed.lo} to ${r.parsed.hi}), ${r.parsed.count} right`, raw: r.parsed.raw, tone: "a" as const, claim: r.claim },
    { label: `${r.agent}, over all ${r.overall.n} questions`, text: r.overall.rate, raw: r.overall.raw, tone: "c" as const, claim: r.claim },
  ]), [0, 12], null, "", [0, 4, 8, 12], "Exact match, Clopper-Pearson 95% interval among outputs that hold a number", "%"));
  diffHost.replaceChildren(forest(t.diffs.map((d) => ({ label: d.label, text: `${d.value} (${d.lo} to ${d.hi}), ${d.outcome}`, raw: d.raw, tone: "open" as const, claim: d.claim })),
    [-0.04, 0.04], 0, "0 (no difference)", [-0.04, -0.02, 0, 0.02, 0.04], "Paired difference in exact match, 95% bootstrap interval"));
}

// The hero: TRQA-Wiki2 exact-match counts read three ways, one block per reading, each titled with its denominator
export function drawReadings(host: HTMLElement, data: StudyData): void {
  host.replaceChildren(...data.readings.map((r) => forest(r.rows.map((row) => ({
    label: row.agent, text: row.n ? `${row.count} of ${row.n} right` : `${row.count} right`, raw: row.raw, tone: "a" as const, claim: row.claim,
  })), [0, 80], null, "", [0, 20, 40, 60, 80], r.title)));
}

// Where the Ecommerce signal sits: the 2,700 pooled answers by agreement count, the right ones filled
export function drawKLedger(host: HTMLElement, data: StudyData): void {
  drawLedgerSvg(host, data.category.k_rows.map((r) => ({ label: `${r.name}: ${r.shown[0]} right, ${r.shown[1]} wrong`, right: r.correct, total: r.total })),
    matchMedia("(max-width: 39.99rem)").matches ? 40 : 64, "Agreement ledger for the pooled TRQA-Ecommerce answers, one cell per answer, right answers filled");
}

const civ = (x: { value: string; lo: string; hi: string }) => `${x.value} (${x.lo} to ${x.hi})`;

// Category-aware intervals beside their question-bootstrap twins, then the 63 leave-one-category-out values as dots
export function drawCategory(host: HTMLElement, locoHost: HTMLElement, data: StudyData): void {
  const c = data.category;
  const domain: [number, number] = [-0.1, 0.4], ticks = [-0.1, 0, 0.1, 0.2, 0.3, 0.4];
  host.replaceChildren(forest(c.rows.map((r) => ({ label: r.label, text: civ(r), raw: r.raw, tone: r.tone, claim: r.claim })), domain, 0, "0 (no excess, no gain)", ticks,
    ""));
  const pct = (v: number) => `${(((v - domain[0]) / (domain[1] - domain[0])) * 100).toFixed(2)}%`;
  const box = el("div", "forest__block");
  box.append(el("p", "forest__title", `Excess after leaving out each of the ${c.loco.n} categories in turn; dashed line at 0`));
  const row = el("div", "forest__row");
  row.dataset.claim = c.loco.claim;
  const label = el("p", "forest__label");
  label.append(el("span", "forest__name", `${c.loco.n} removals`), document.createTextNode(" "), el("span", "forest__value", `${c.loco.min} to ${c.loco.max}`));
  const track = el("div", "forest__track loco__track");
  track.setAttribute("aria-hidden", "true");
  const ref = el("span", "forest__ref"); ref.style.left = pct(0); track.append(ref);
  c.loco.values.forEach((v, i) => { const dot = el("span", "loco__dot"); dot.style.left = pct(v); dot.style.top = `${20 + (i % 4) * 20}%`; track.append(dot); });
  row.append(label, track);
  const axis = el("div", "forest__axis");
  axis.setAttribute("aria-hidden", "true");
  for (const t of ticks) { const tick = el("span", "forest__tick", `${t}`); tick.style.left = pct(t); axis.append(tick); }
  box.append(row, axis);
  locoHost.replaceChildren(box);
  locoHost.setAttribute("aria-label", `Leave one category out on TRQA-Ecommerce: over ${c.loco.n} removals the pooled excess stays between ${c.loco.min} and ${c.loco.max}, all above 0`);
}

// Permutation nulls: the null mean and its central 95% of 10,000 permutations, against the observed AUROC(k)
export function drawPermutations(host: HTMLElement, data: StudyData): void {
  const c = data.category;
  const observed = { label: "Observed pooled AUROC(k)", text: c.observed, raw: [c.observed_raw, c.observed_raw, c.observed_raw] as [number, number, number], tone: "a" as const, claim: "C65" };
  host.replaceChildren(forest([...c.permutations.map((r) => ({ label: r.label, text: civ(r), raw: r.raw, tone: "open" as const, claim: r.claim })), observed],
    [0.4, 0.7], c.observed_raw, `${c.observed}, the observed pooled AUROC(k)`, [0.4, 0.5, 0.6, 0.7], "Null AUROC(k), mean and central 95% of permutations"));
}

// Outputs with no number as a share of each run's outputs, split by kind; the bar's full width is all outputs
export function drawKinds(host: HTMLElement, data: StudyData): void {
  const names = ["refusal", "other text", "empty", "in words"];
  const rows = data.kinds.map((k) => {
    const row = el("div", "kinds__row");
    row.append(el("p", "kinds__label", `${k.run}: ${k.shown} of ${k.n.toLocaleString("en-US")}`));
    const track = el("div", "kinds__track");
    track.setAttribute("aria-hidden", "true");
    k.parts.forEach((v, i) => { if (!v) return; const seg = el("span", `kinds__seg kinds__seg--${i}`); seg.style.width = `${((100 * v) / k.n).toFixed(2)}%`; track.append(seg); });
    row.append(track);
    return row;
  });
  const key = el("p", "figure-key");
  names.forEach((n, i) => { const item = el("span", "key-item"); item.append(el("span", `key kinds__seg--${i}`), document.createTextNode(` ${n}`)); key.append(item); });
  const rest = el("span", "key-item"); rest.append(el("span", "key kinds__seg--rest"), document.createTextNode(" holds a number")); key.append(rest);
  host.replaceChildren(...rows, key);
  host.setAttribute("aria-label", `Outputs with no number as a share of each run's outputs: ${data.kinds.map((k) => `${k.run} ${k.shown} of ${k.n.toLocaleString("en-US")}`).join("; ")}`);
}
