// Strict policy loader. Own code.
// Refuses unknown keys anywhere in the file and refuses to start without floors
// (PREDICTIONS.md / interim incident 1: a renamed key must not silently drop a rule).
import { readFileSync } from "node:fs";

export type Tier = "low" | "high";
export type Prices = { input: number; cache_read: number; cache_write: number; output: number };
export type ModelSpec = {
  provider: string; id: string; company: string; price_per_mtok: Prices;
  price_source: string; price_checked: string; cache_lifetime_s: number;
};
export type Floor = { name: string; min_tier: Tier; path_globs: string[] };
export type Policy = {
  version: string; description: string;
  models: Record<Tier, ModelSpec>;
  reference_model: { name: string; price_per_mtok: Prices; price_source: string; price_checked: string; label: string };
  start_tier: Tier;
  ceilings: { max_calls_per_task: number; max_reference_cost_usd_per_task: number };
  latency_target_s_per_call_p90: number;
  floors: Floor[];
  rules: {
    step_up: { errors_in_last_3_tool_results: number; same_file_edits: number; turns_without_progress: number; failing_tests_and_turns_without_progress: number };
    step_down: { clean_turns_on_high: number };
    no_switch: { cooldown_turns_after_switch: number; step_down_horizon_calls: number; step_down_requires_saving_over_horizon: boolean };
  };
  engine2_score: {
    weights: { error_rate: number; failing_tests: number; same_file_edits: number; no_progress: number };
    step_up_at: number; step_down_at: number; step_down_clean_turns: number;
  };
};

const PRICES = { input: 0, cache_read: 0, cache_write: 0, output: 0 };
const MODEL = { provider: "", id: "", company: "", price_per_mtok: PRICES, price_source: "", price_checked: "", cache_lifetime_s: 0 };
// The shape every key is checked against. Arrays are checked element by element against [0].
const SCHEMA: any = {
  version: "", description: "",
  models: { low: MODEL, high: MODEL },
  reference_model: { name: "", price_per_mtok: PRICES, price_source: "", price_checked: "", label: "" },
  start_tier: "",
  ceilings: { max_calls_per_task: 0, max_reference_cost_usd_per_task: 0 },
  latency_target_s_per_call_p90: 0,
  floors: [{ name: "", min_tier: "", path_globs: [""] }],
  rules: {
    step_up: { errors_in_last_3_tool_results: 0, same_file_edits: 0, turns_without_progress: 0, failing_tests_and_turns_without_progress: 0 },
    step_down: { clean_turns_on_high: 0 },
    no_switch: { cooldown_turns_after_switch: 0, step_down_horizon_calls: 0, step_down_requires_saving_over_horizon: true },
  },
  engine2_score: {
    weights: { error_rate: 0, failing_tests: 0, same_file_edits: 0, no_progress: 0 },
    step_up_at: 0, step_down_at: 0, step_down_clean_turns: 0,
  },
};

function check(value: any, shape: any, path: string, errors: string[]): void {
  if (Array.isArray(shape)) {
    if (!Array.isArray(value)) { errors.push(`${path}: expected a list`); return; }
    value.forEach((v, i) => check(v, shape[0], `${path}[${i}]`, errors));
    return;
  }
  if (shape !== null && typeof shape === "object") {
    if (value === null || typeof value !== "object" || Array.isArray(value)) { errors.push(`${path}: expected an object`); return; }
    for (const k of Object.keys(value)) if (!(k in shape)) errors.push(`${path}.${k}: unknown key`);
    for (const k of Object.keys(shape)) if (!(k in value)) errors.push(`${path}.${k}: missing`);
    for (const k of Object.keys(shape)) if (k in value) check(value[k], shape[k], `${path}.${k}`, errors);
    return;
  }
  if (typeof value !== typeof shape) errors.push(`${path}: expected ${typeof shape}, got ${typeof value}`);
}

export function validatePolicy(raw: any): Policy {
  const errors: string[] = [];
  check(raw, SCHEMA, "policy", errors);
  if (!errors.length) {
    if (!raw.floors.length) errors.push("policy.floors: at least one floor is required");
    for (const f of raw.floors) {
      if (f.min_tier !== "low" && f.min_tier !== "high") errors.push(`floor ${f.name}: min_tier must be low or high`);
      if (!f.path_globs.length) errors.push(`floor ${f.name}: needs at least one path glob`);
    }
    if (raw.start_tier !== "low" && raw.start_tier !== "high") errors.push("policy.start_tier: must be low or high");
    const lo = raw.models.low.price_per_mtok, hi = raw.models.high.price_per_mtok;
    if (hi.input < 3 * lo.input || hi.output < 3 * lo.output) errors.push("models: high must cost at least 3x low on input and on output");
    if (raw.models.low.company === raw.models.high.company) errors.push("models: low and high must come from different companies");
  }
  if (errors.length) throw new Error("POLICY REFUSED (router will not start):\n  " + errors.join("\n  "));
  return raw as Policy;
}

export function loadPolicy(path: string): Policy {
  return validatePolicy(JSON.parse(readFileSync(path, "utf8")));
}

// Minimal glob: ** = any characters including '/', * = any characters except '/'.
export function globMatch(glob: string, path: string): boolean {
  const re = glob
    .replace(/[.+^${}()|[\]\\]/g, "\\$&")
    .replace(/\*\*\//g, "\u0000")
    .replace(/\*\*/g, "\u0001")
    .replace(/\*/g, "[^/]*")
    .replace(/\u0000/g, "(?:.*/)?")
    .replace(/\u0001/g, ".*");
  return new RegExp(`^${re}$`).test(path.replace(/^\.?\//, ""));
}
