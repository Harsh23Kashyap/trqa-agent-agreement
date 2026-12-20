// Loads public/data.json, which build/project_data.py writes from validated results only.
export type Score = "agreement" | "control";

export interface Claim { id: string; text: string; label: string; display_values: string[]; evidence: string[] }
export interface LedgerRow { k: number; correct: number; total: number; claim: string; shown: [string, string, string] }
export interface ThresholdEntry {
  t: number; answered: number; n: number; correct: number; correct_total: number;
  interval: [string, string] | null;
  shown: { answered: string; accuracy: string; coverage: string | null; correct: string | null };
  claims: string[];
}
export interface Interval { value: string; lo: string; hi: string; raw: [number, number, number]; claim: string }
export interface Decision {
  id: string; label: string; scale: "diff" | "auroc"; claim: string; null: number; outcome: string;
  floor: { value: number; min: number };
  value: string | null; lo: string | null; hi: string | null; raw: [number, number, number] | null;
}
export interface ParseRow {
  agent: string; claim: string;
  parsed: { count: string; n: string; rate: string; lo: string; hi: string; raw: [number, number, number] };
  overall: { n: string; rate: string; raw: [number, number, number] };
}
export interface ParseDiff { id: string; label: string; claim: string; outcome: string; value: string; lo: string; hi: string; raw: [number, number, number] }
export interface Stratum { name: string; n: number; correct: number; shown: [string, string]; auroc: Interval; excess: Interval }

export interface CountRow { agent: string; claim: string; count: string; n: string | null; raw: [number, number, number] }
export interface Reading { id: string; claim: string; title: string; rows: CountRow[] }
export interface KRow { k: number; name: string; correct: number; total: number; claim: string; shown: [string, string] }
export interface ClaimInterval { label: string; tone: "a" | "c" | "d" | "open"; value: string; lo: string; hi: string; raw: [number, number, number]; claim: string }
export interface Category {
  split: string; k_rows: KRow[]; rows: ClaimInterval[];
  loco: { claim: string; values: number[]; n: string; min: string; max: string; full: string; full_raw: number; drop_top: string };
  permutations: ClaimInterval[]; observed: string; observed_raw: number;
}

export interface StudyData {
  schema: number;
  package_version: string;
  data_sha256: string;
  study: { split: string; n: number; correct: number; target: string; peers: string[]; control_peers: string[]; source: string };
  ledger: Record<Score, LedgerRow[]>;
  thresholds: Record<Score, ThresholdEntry[]>;
  rule_fixed_before_seal: number;
  auroc: {
    agreement: Interval; control: Interval; diff: Interval;
    strata: { name: string; n: number; correct: number; auroc: string; claim: string }[];
    each_agent: { agent: string; correct: number; auroc: string; claim: string }[];
  };
  paper_wiki1: { agent: string; cells: string[]; claim: string }[];
  paper_wiki2: { agent: string; off: { col: number; ours: string; printed: string }[]; claim: string }[];
  ecommerce: { split: string; n: number; units: number; positives: number; shown: { n: string; units: string; positives: string };
    correct_by_agent: Record<string, string>; decisions: Decision[] };
  wiki2_amendment: { strata: Stratum[]; null: Interval; excess: Interval };
  validation: { record: string; passed: boolean; n_checks: number; n_failed: number; rerun_matched: boolean; corruptions: number; corruptions_rejected: number;
    amendment: { record: string; passed: boolean; n_checks: number; checks_passed: number; corruptions: number; corruptions_rejected: number; rerun_compared: string };
    amendment3: { record: string; passed: boolean; n_checks: number; checks_passed: string; checks: string; corruptions: number; corruptions_rejected: number; rerun_matched: boolean; rerun_compared: string };
    amendment4: { record: string; passed: boolean; n_checks: number; checks_passed: string; checks: string; corruptions: number; corruptions_rejected: number; rerun_matched: boolean; rerun_compared: string } };
  parse_table5: { split: string; rows: ParseRow[]; diffs: ParseDiff[] };
  readings: Reading[];
  kinds: { run: string; claim: string; n: number; unparsed: number; shown: string; parts: [number, number, number, number] }[];
  category: Category;
  claims: Claim[];
}

function isShape(d: unknown): d is StudyData {
  if (typeof d !== "object" || d === null) return false;
  const x = d as Partial<StudyData>;
  return x.schema === 1 && Array.isArray(x.claims) && typeof x.data_sha256 === "string" && !!x.ledger && !!x.thresholds
    && Array.isArray(x.ledger.agreement) && Array.isArray(x.thresholds.control) && !!x.auroc && Array.isArray(x.paper_wiki1) && Array.isArray(x.paper_wiki2)
    && !!x.ecommerce && Array.isArray(x.ecommerce.decisions) && !!x.wiki2_amendment && Array.isArray(x.wiki2_amendment.strata) && !!x.validation?.amendment && !!x.validation?.amendment3 && !!x.validation?.amendment4 && Array.isArray(x.parse_table5?.rows)
    && Array.isArray(x.readings) && Array.isArray(x.kinds) && Array.isArray(x.category?.k_rows) && Array.isArray(x.category?.loco?.values) && Array.isArray(x.category?.permutations);
}

let attempt = 0;

// The first request matches the <link rel="preload"> in index.html, so the data downloads beside the script; a Retry
// asks the server again with its own address, past any stored failure.
export async function loadData(): Promise<StudyData> {
  attempt += 1;
  const url = new URL("data.json", document.baseURI);
  if (attempt > 1) url.searchParams.set("retry", String(attempt));
  const res = await fetch(url, attempt > 1 ? { cache: "no-store" } : {});
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const data: unknown = await res.json();
  if (!isShape(data)) throw new Error("unexpected data shape");
  return data;
}
