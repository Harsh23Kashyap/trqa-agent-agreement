import "@fontsource-variable/archivo/standard.css";
import "@fontsource-variable/source-serif-4/wght.css";
import "./base.css";
import "./site.css";
import { loadData, type Score, type StudyData } from "./data";
import { readPrefs, writePrefs } from "./prefs";
import { downloadJson } from "./export";
import { Playback, reducedMotion } from "./playback";
import { claimItem, drawCategory, drawKinds, drawChecks, drawExploreForest, drawKLedger, drawLedger, drawLedgerSvg, drawMatchGrid, drawParseForest, drawPermutations, drawReadings, drawWiki2Forest, fillDecisions, markThreshold } from "./views";

const PREFS_KEY = "trqa-agreement-prefs";
interface Prefs { theme: "light" | "dark" | "system"; score: Score; threshold: number }
const DEFAULTS: Prefs = { theme: "system", score: "agreement", threshold: 1 };

const status = document.querySelector<HTMLElement>("#status")!;
const errorBox = document.querySelector<HTMLElement>("#error")!;
const main = document.querySelector<HTMLElement>("#main")!;
const $ = <T extends HTMLElement>(sel: string) => document.querySelector<T>(sel)!;

function cleanPrefs(raw: Prefs): Prefs {
  return {
    theme: raw.theme === "light" || raw.theme === "dark" ? raw.theme : "system",
    score: raw.score === "control" ? "control" : "agreement",
    threshold: [0, 1, 2].includes(Number(raw.threshold)) ? Number(raw.threshold) : 1,
  };
}

let prefs = cleanPrefs(readPrefs<Prefs>(PREFS_KEY, DEFAULTS));
let data: StudyData | null = null;

function applyTheme(): void {
  const root = document.documentElement;
  if (prefs.theme === "system") root.removeAttribute("data-theme");
  else root.setAttribute("data-theme", prefs.theme);
  const dark = prefs.theme === "dark" || (prefs.theme === "system" && matchMedia("(prefers-color-scheme: dark)").matches);
  const btn = $("#theme-toggle");
  btn.setAttribute("aria-label", `Switch to the ${dark ? "light" : "dark"} colour theme`);
  btn.setAttribute("aria-pressed", String(dark));
  $("#theme-state").textContent = prefs.theme === "system" ? "Colour theme follows the system" : `Colour theme: ${prefs.theme}, saved on this device`;
  if (data) { drawGrids(data); drawFigures(data); }
}

const ROW_LABEL: Record<number, string> = { 2: "Both other agents agree", 1: "One other agent agrees", 0: "Neither agrees" };

function drawFigures(d: StudyData): void {
  drawLedgerSvg($("#method-ledger"), d.ledger.agreement.map((r) => ({ label: `${ROW_LABEL[r.k]}: right on ${r.shown[0]} of ${r.shown[1]} (${r.shown[2]})`, right: r.correct, total: r.total })),
    40, "Agreement ledger, one cell per TRQA-Wiki2 test question, Search-o1's right answers filled");
  const e = d.thresholds.agreement.find((x) => x.t === d.rule_fixed_before_seal)!;
  const note = `Right on ${e.shown.correct} of ${e.shown.answered} (${e.shown.accuracy}); one cell per answered question`;
  $("#limits-ledger-note").textContent = note;
  drawLedgerSvg($("#limits-ledger"), [{ label: note, labelOutside: true, right: e.correct, total: e.answered }],
    20, "Questions the rule answers, one cell each, Search-o1's right answers filled");
  drawKLedger($("#k-ledger"), d);
}

function drawGrids(d: StudyData): void {
  drawMatchGrid($("#grid-wiki1"), d, "wiki1");
  drawMatchGrid($("#grid-wiki2"), d, "wiki2");
}

function currentEntry(d: StudyData) {
  return d.thresholds[prefs.score].find((e) => e.t === prefs.threshold)!;
}

function describe(d: StudyData, score: Score, t: number): { answered: string; accuracy: string; kept: string } {
  const e = d.thresholds[score].find((x) => x.t === t)!;
  const answered = e.t === 0 ? `All ${e.shown.answered}` : `${e.shown.answered} of ${d.thresholds[score][0].shown.answered} (${e.shown.coverage})`;
  const accuracy = e.interval ? `${e.shown.accuracy} (Clopper-Pearson ${e.interval[0]} to ${e.interval[1]})` : `${e.shown.accuracy} (no interval planned)`;
  const kept = e.t === 0 ? `All ${d.study.correct}` : `${e.shown.correct} of ${d.study.correct}`;
  return { answered, accuracy, kept };
}

function renderBench(): void {
  if (!data) return;
  const d = data;
  const e = currentEntry(d);
  const now = describe(d, prefs.score, prefs.threshold);
  $("#readout-answered").textContent = now.answered;
  $("#readout-accuracy").textContent = now.accuracy;
  $("#readout-kept").textContent = now.kept;
  $("#readout-empty").hidden = e.answered > 0;
  const other: Score = prefs.score === "agreement" ? "control" : "agreement";
  const o = describe(d, other, prefs.threshold);
  const otherName = other === "control" ? "the control (same-model runs)" : "the other agents";
  $("#readout-compare").textContent = prefs.threshold === 0
    ? "A threshold of 0 answers every question under either score."
    : `With ${otherName} as the score, the same threshold answers ${o.answered.toLowerCase()} at ${o.accuracy.split(" (")[0]} accuracy and keeps ${o.kept}.`;
  $("#readout-title").textContent = `The chosen rule: ${prefs.score === "agreement" ? "other agents" : "same-model runs"} agree, threshold ${prefs.threshold}`;
  markThreshold($("#bench-ledger-agreement"), prefs.threshold, d);
  markThreshold($("#bench-ledger-control"), prefs.threshold, d);
  $("#bench-ledger-agreement").closest(".ledger-figure")!.classList.toggle("is-chosen", prefs.score === "agreement");
  $("#bench-ledger-control").closest(".ledger-figure")!.classList.toggle("is-chosen", prefs.score === "control");
  const byId = new Map(d.claims.map((c) => [c.id, c]));
  $("#bench-evidence").replaceChildren(...e.claims.map((id) => claimItem(byId.get(id)!)));
  document.querySelectorAll<HTMLInputElement>('input[name="score"]').forEach((i) => { i.checked = i.value === prefs.score; });
  document.querySelectorAll<HTMLInputElement>('input[name="threshold"]').forEach((i) => { i.checked = Number(i.value) === prefs.threshold; });
  const r = recordBody(d);
  $("#record-preview").textContent = JSON.stringify({ score: r.score, threshold: r.threshold, n: r.n, answered: r.answered, correct: r.correct, interval: r.interval, claims: e.claims, data_sha256: `${d.data_sha256.slice(0, 12)}...` }, null, 1);
  writePrefs(PREFS_KEY, prefs);
}

function recordBody(d: StudyData) {
  const e = currentEntry(d);
  return {
    split: d.study.split, target: d.study.target, score: prefs.score, threshold: prefs.threshold,
    n: e.n, answered: e.answered, correct: e.correct, correct_total: e.correct_total,
    shown: e.shown, interval: e.interval,
    rule: `Answer when at least ${prefs.threshold} of the two ${prefs.score === "agreement" ? "other agents" : "same-model runs"} give Search-o1's exact answer; otherwise hand the question to a fallback.`,
  };
}

function exportRecord(): void {
  if (!data) return;
  const e = currentEntry(data);
  const filename = `trqa-fallback-record-${prefs.score}-t${prefs.threshold}.json`;
  downloadJson(filename, { record: recordBody(data) }, data, e.claims);
  $("#export-status").textContent = `Saved ${filename}. Check it with python3 website/tools/check_export.py ${filename}`;
}

function setupBench(d: StudyData): void {
  drawLedger($("#bench-ledger-agreement"), d, "agreement");
  drawLedger($("#bench-ledger-control"), d, "control");
  document.querySelectorAll<HTMLInputElement>('input[name="score"]').forEach((i) => i.addEventListener("change", () => { playback.pause(); prefs.score = i.value as Score; renderBench(); }));
  document.querySelectorAll<HTMLInputElement>('input[name="threshold"]').forEach((i) => i.addEventListener("change", () => { playback.pause(); prefs.threshold = Number(i.value); renderBench(); }));
  const playBtn = $("#play"), playLabel = $("#play-label"), playState = $("#playstate");
  const playback = new Playback(3, 1200, (i) => { prefs.threshold = i; renderBench(); }, (s) => {
    playLabel.textContent = s === "playing" ? "Pause" : "Step through thresholds";
    playBtn.setAttribute("aria-pressed", String(s === "playing"));
    playState.textContent = s === "playing" ? "Playback running" : s === "paused" ? `Playback paused at threshold ${prefs.threshold}` : "Playback done at threshold 2";
  });
  playBtn.addEventListener("click", () => {
    if (playBtn.getAttribute("aria-pressed") === "true") { playback.pause(); return; }
    if (prefs.threshold >= 2) playback.jump(0); else playback.jump(prefs.threshold);
    playback.play();
  });
  $("#reset").addEventListener("click", () => { playback.reset(); playback.jump(d.rule_fixed_before_seal); playState.textContent = "Threshold reset to the rule fixed on Wiki1"; });
  for (const id of ["#export-bench", "#export-hero", "#export-nav"]) {
    const b = $<HTMLButtonElement>(id);
    b.disabled = false;
    b.addEventListener("click", exportRecord);
  }
  $("#export-status").textContent = "Ready: the record follows the rule chosen above.";
  renderBench();
}

// The hero first, then each later figure in its own task, so no single task holds the main thread for long
const nextTask = () => new Promise<void>((done) => setTimeout(done, 0));

async function render(d: StudyData): Promise<void> {
  drawReadings($("#hero-readings"), d);
  const steps: (() => void)[] = [
    () => drawFigures(d),
    () => { drawGrids(d); drawParseForest($("#parse-chart"), $("#parse-diff"), d); fillDecisions($("#decision-table tbody"), d); },
    () => { drawKinds($("#kinds-chart"), d); drawCategory($("#category-chart"), $("#loco-chart"), d); drawPermutations($("#perm-chart"), d); },
    () => { drawWiki2Forest($("#interval-chart"), d); drawExploreForest($("#explore-chart"), $("#explore-excess"), d); },
    () => { drawChecks($("#check-ledger"), d); $("#claims-list").replaceChildren(...d.claims.map((c) => claimItem(c))); },
    () => setupBench(d),
  ];
  for (const step of steps) { await nextTask(); step(); }
}

async function mountMoment(): Promise<void> {
  try {
    await import(/* @vite-ignore */ new URL("assets/moments/moments.js", document.baseURI).href);
  } catch {
    document.querySelector("[data-moment]")?.classList.add("mo-safe");
  }
}

async function start(): Promise<void> {
  status.setAttribute("aria-busy", "true");
  status.textContent = "Loading saved results";
  errorBox.hidden = true;
  $("#boot").hidden = false;
  try {
    data = await loadData();
    await render(data);
    $("#boot").hidden = true;
    $("#site-footer").hidden = false;
    main.setAttribute("data-ready", "");
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    void mountMoment();
  } catch {
    data = null;
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    errorBox.hidden = false;
  }
}

$("#theme-toggle").addEventListener("click", () => {
  const dark = prefs.theme === "dark" || (prefs.theme === "system" && matchMedia("(prefers-color-scheme: dark)").matches);
  prefs.theme = dark ? "light" : "dark";
  applyTheme();
  writePrefs(PREFS_KEY, prefs);
});
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", applyTheme);
reducedMotion.addEventListener("change", () => renderBench());
document.querySelector("#retry")!.addEventListener("click", () => void start());
applyTheme();
void start();
