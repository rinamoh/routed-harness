// routed-harness Pi extension, part 2: routing for configurations D (rules engine) and E (score engine).
// Own code. Loaded as a second --extension only when ROUTER_CONFIG is D or E; part 1 (index.ts:
// pacing, call trace, ceiling) is unchanged and shared with A and B.
//
// Level of routing: between model calls inside one Pi run. After each turn (one model response and
// its tool calls) the engine advises a tier, decide.ts applies floors -> ceiling -> no-switch, and a
// switch is made with pi.setModel(), which takes effect on the next call (checked per call in the
// trace: "served_tier" vs "decided_tier"). The request prefix is never rewritten: a switch only
// changes which model reads the same conversation, so nothing is lost except the old model's cache.
import { appendFileSync, mkdirSync, writeFileSync } from "node:fs";
import { loadPolicy, globMatch, type Policy, type Tier } from "./policy.ts";
import { engineByName, type Features } from "./engines.ts";
import { decide, type CacheState, type Decision } from "./decide.ts";

const CONFIG = process.env.ROUTER_CONFIG ?? "unset";
const ENGINE = process.env.ROUTER_ENGINE ?? (CONFIG === "E" ? "score" : "rules");
const POLICY_PATH = process.env.ROUTER_POLICY ?? "/tmp/routed-harness/router/policy.json";
const OUT_DIR = process.env.ROUTER_TRACE_DIR ?? "/logs/agent/router";
const TRACE = `${OUT_DIR}/decisions.jsonl`;
const FAIL_RE = /\b(\d+ failed|FAILED|AssertionError|Traceback \(most recent call last\)|ERROR collecting)\b/;
const EDIT_TOOLS = new Set(["edit", "write"]);
// Google's documented last-resort value for function calls Gemini did not generate (history from
// another model). Without it, Gemini 3.x answers 400 "Function call is missing a thought_signature"
// on the first call after a low (NVIDIA) -> high (Google) switch (runs/D/2026-12-12__08-03-50, call 9).
// Google warns it degrades model performance; every use is logged.
export const SKIP_SIGNATURE = "skip_thought_signature_validator";

// Adds the bypass to the first functionCall part of every model turn that has no signature.
// Deterministic (same history -> same bytes), so it does not break Gemini's cache between calls.
export function addMissingThoughtSignatures(payload: any): number {
  const contents = payload?.contents ?? payload?.request?.contents;
  if (!Array.isArray(contents)) return 0;
  let added = 0;
  for (const c of contents) {
    if (c?.role !== "model" || !Array.isArray(c.parts)) continue;
    const first = c.parts.find((p: any) => p && p.functionCall);
    if (first && !first.thoughtSignature && !first.thought_signature) { first.thoughtSignature = SKIP_SIGNATURE; added += 1; }
  }
  return added;
}
const PATH_TOOLS = new Set(["read", "edit", "write"]);

function log(rec: Record<string, unknown>): void {
  try { appendFileSync(TRACE, JSON.stringify({ ts: new Date().toISOString(), config: CONFIG, ...rec }) + "\n"); } catch { /* never break a run */ }
}
const usd = (tokens: number, perMTok: number) => (tokens * perMTok) / 1_000_000;

export default function (pi: any) {
  try { mkdirSync(OUT_DIR, { recursive: true }); } catch { /* ignore */ }
  const pol: Policy = loadPolicy(POLICY_PATH); // throws (router refuses to start) on a bad policy
  const engine = engineByName(ENGINE);
  log({ kind: "router_loaded", policy_version: pol.version, engine: engine.name, start_tier: pol.start_tier,
        low: pol.models.low.id, high: pol.models.high.id, floors: pol.floors.map((f) => f.name) });

  let tier: Tier = pol.start_tier;
  let routingOff = false;
  let calls = 0, turns = 0, turnsSinceSwitch = 99, switches = 0;
  let floorHit: string | undefined;
  const recentErrors: boolean[] = [];
  const editsByPath = new Map<string, number>();
  let failingTests = false, turnErrored = false, turnProgress = false;
  let turnsWithoutProgress = 0, cleanTurns = 0;
  const cache: CacheState = { prompt_tokens: 0, last_call_ms: { low: 0, high: 0 }, last_prompt: { low: 0, high: 0 } };
  const mix: Record<Tier, number> = { low: 0, high: 0 };
  const tok = { input: 0, cacheRead: 0, cacheWrite: 0, output: 0 };
  let refCost = 0, pinnedHighEstimate = 0, referenceModelEstimate = 0;
  const decisions: Decision[] = [];
  let lastUsage: Record<string, number> | undefined;

  async function applyTier(t: Tier, ctx: any, why: string): Promise<boolean> {
    const spec = pol.models[t];
    const model = ctx?.modelRegistry?.find?.(spec.provider, spec.id);
    const ok = model ? await pi.setModel(model) : false;
    log({ kind: "set_model", to_tier: t, provider: spec.provider, model: spec.id, ok, why });
    return ok;
  }

  pi.on("before_agent_start", async (_e: any, ctx: any) => {
    const servingHigh = ctx?.model?.provider === pol.models.high.provider;
    const current: Tier = servingHigh ? "high" : "low";
    if (current !== tier) await applyTier(tier, ctx, "start tier from policy");
  });

  let signatureBypassCalls = 0;
  pi.on("before_provider_request", async (event: any, ctx: any) => {
    if (ctx?.model?.provider !== pol.models.high.provider || pol.models.high.provider !== "google") return;
    const added = addMissingThoughtSignatures(event?.payload);
    if (added > 0) {
      signatureBypassCalls += 1;
      log({ kind: "thought_signature_bypass", call: calls + 1, function_calls_marked: added,
            note: "tool calls written by the other provider carry no Gemini thought signature; marked with Google's documented bypass value" });
      return event.payload;
    }
  });

  pi.on("tool_call", async (event: any) => {
    const name = event?.toolName;
    const path = event?.input?.path ?? event?.input?.file_path;
    if (PATH_TOOLS.has(name) && typeof path === "string") {
      for (const f of pol.floors) if (f.path_globs.some((g) => globMatch(g, path))) {
        if (!floorHit) log({ kind: "floor_triggered", floor: f.name, path });
        floorHit = f.name; // sticky for the rest of the task
      }
      if (EDIT_TOOLS.has(name)) editsByPath.set(path, (editsByPath.get(path) ?? 0) + 1);
    }
  });

  pi.on("tool_result", async (event: any) => {
    const isError = Boolean(event?.isError);
    recentErrors.push(isError);
    while (recentErrors.length > 3) recentErrors.shift();
    if (isError) turnErrored = true;
    if (EDIT_TOOLS.has(event?.toolName) && !isError) turnProgress = true;
    if (event?.toolName === "bash") {
      const text = JSON.stringify(event?.content ?? "");
      if (FAIL_RE.test(text)) failingTests = true;
    }
  });

  pi.on("message_end", async (event: any) => {
    const m = event?.message;
    if (!m || m.role !== "assistant") return;
    calls += 1;
    const served: Tier = m.provider === pol.models.high.provider ? "high" : "low";
    const u = m.usage ?? {};
    const inp = u.input ?? 0, cr = u.cacheRead ?? 0, cw = u.cacheWrite ?? 0, out = u.output ?? 0;
    const prompt = inp + cr + cw;
    mix[served] += 1;
    tok.input += inp; tok.cacheRead += cr; tok.cacheWrite += cw; tok.output += out;
    const p = pol.models[served].price_per_mtok, h = pol.models.high.price_per_mtok, r = pol.reference_model.price_per_mtok;
    refCost += usd(inp, p.input) + usd(cr, p.cache_read) + usd(cw, p.cache_write) + usd(out, p.output);
    pinnedHighEstimate += usd(inp, h.input) + usd(cr, h.cache_read) + usd(cw, h.cache_write) + usd(out, h.output);
    referenceModelEstimate += usd(inp + cw, r.input) + usd(cr, r.cache_read) + usd(out, r.output);
    if (prompt > 0) {
      cache.prompt_tokens = prompt; cache.last_call_ms[served] = Date.now(); cache.last_prompt[served] = prompt;
    }
    lastUsage = { input: inp, cacheRead: cr, cacheWrite: cw, output: out };
    const last = decisions[decisions.length - 1];
    log({ kind: "served", call: calls, served_tier: served, decided_tier: tier, model: m.model,
          matches_decision: served === tier, usage: lastUsage,
          last_estimate_next_usd: last ? (last.switched ? last.estimate.switch_next_usd : last.estimate.stay_next_usd) : undefined,
          actual_input_cost_usd: usd(inp, p.input) + usd(cr, p.cache_read) + usd(cw, p.cache_write) });
  });

  pi.on("session_compact", async () => {
    cache.last_call_ms = { low: 0, high: 0 }; cache.last_prompt = { low: 0, high: 0 };
    log({ kind: "cache_reset", reason: "compaction rewrote the history; every tier is cold, so a switch now costs no lost cache" });
  });

  pi.on("turn_end", async (_e: any, ctx: any) => {
    turns += 1; turnsSinceSwitch += 1;
    turnsWithoutProgress = turnProgress ? 0 : turnsWithoutProgress + 1;
    cleanTurns = turnErrored ? 0 : cleanTurns + 1;
    const features: Features = {
      tier, errors_last3: recentErrors.filter(Boolean).length, failing_tests_seen: failingTests,
      same_file_edits: Math.max(0, ...editsByPath.values()), turns_without_progress: turnsWithoutProgress, clean_turns: cleanTurns,
    };
    turnErrored = false; turnProgress = false;
    if (routingOff) { log({ kind: "decision", turn: turns, rule: "routing off (/route off): pinned", from: tier, to: tier, switched: false }); return; }
    const advice = engine.suggest(features, pol);
    const d = decide(pol, tier, advice, floorHit, refCost, turnsSinceSwitch, cache, Date.now());
    decisions.push(d);
    log({ kind: "decision", turn: turns, after_call: calls, engine: engine.name, features, advice, rule: d.rule,
          floor: d.floor, from: d.from, to: d.to, switched: d.switched, estimate: d.estimate,
          reported_usage_last_call: lastUsage, ref_cost_so_far_usd: refCost, policy_version: pol.version });
    if (d.switched) {
      const ok = await applyTier(d.to, ctx, d.rule);
      if (ok) { tier = d.to; switches += 1; turnsSinceSwitch = 0; failingTests = false; editsByPath.clear(); }
    }
  });

  pi.registerCommand?.("route", {
    description: "Explain the router's latest decisions; '/route off' pins the strong model",
    handler: async (args: string, ctx: any) => {
      if (String(args ?? "").trim() === "off") {
        routingOff = true; await applyTier("high", ctx, "/route off"); tier = "high";
        ctx?.ui?.notify?.("Routing off: pinned to the strong model for the rest of this session.", "info");
        return;
      }
      const lines = decisions.slice(-5).map((d, i) =>
        `${i + 1}. ${d.switched ? `switched ${d.from} -> ${d.to}` : `stayed on ${d.from}`} because ${d.rule}; ` +
        `next call: stay $${d.estimate.stay_next_usd.toFixed(5)} vs switch $${d.estimate.switch_next_usd.toFixed(5)}`);
      ctx?.ui?.notify?.(lines.join("\n") || "No decisions yet.", "info");
    },
  });

  pi.on("agent_end", async () => {
    const receipt = {
      config: CONFIG, engine: engine.name, policy_version: pol.version,
      calls, model_mix: mix, switches, thought_signature_bypass_calls: signatureBypassCalls, floor_triggered: floorHit ?? null, routing_off: routingOff,
      tokens: tok,
      cache_hit_rate: tok.input + tok.cacheRead + tok.cacheWrite > 0 ? tok.cacheRead / (tok.input + tok.cacheRead + tok.cacheWrite) : 0,
      actual_spend_usd: 0,
      reference_cost_usd_at_published_prices: refCost,
      estimate_if_pinned_to_high_usd: pinnedHighEstimate,
      estimate_on_reference_model_usd: referenceModelEstimate,
      reference_model: pol.reference_model.name,
      label: "Costs other than actual_spend are estimates: reported tokens x published prices (dates in policy.json).",
    };
    log({ kind: "receipt", ...receipt });
    try { writeFileSync(`${OUT_DIR}/receipt.json`, JSON.stringify(receipt, null, 2) + "\n"); } catch { /* ignore */ }
  });
}
