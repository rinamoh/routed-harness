// Policy decision and switch-cost estimate. Own code.
// Order (fixed): engine advice -> floors -> ceiling -> no-switch rule. A floor is applied after the
// engine, so neither the engine nor anything in the task text can route below it.
import type { Policy, Prices, Tier } from "./policy.ts";
import type { Advice } from "./engines.ts";

export type CacheState = {
  prompt_tokens: number;           // last provider-reported prompt (input + cacheRead + cacheWrite)
  last_call_ms: Record<Tier, number>; // when each tier last served a call (0 = never)
  last_prompt: Record<Tier, number>;  // prompt size each tier last saw (what it may still have cached)
};
export type Estimate = { stay_next_usd: number; switch_next_usd: number; stay_horizon_usd: number; switch_horizon_usd: number; cache_warm_current: boolean; cache_warm_target: boolean; prefix_tokens: number; horizon_calls: number };
export type Decision = {
  from: Tier; to: Tier; switched: boolean; rule: string;
  advice: Advice; floor?: string; estimate: Estimate;
};

const GROWTH = 2_000; // new tokens per call (last tool result + reply), measured order of magnitude
const perTok = (usdPerMTok: number) => usdPerMTok / 1_000_000;

// Tokens not already cached are billed at the cache-write price where the provider charges one
// (Anthropic-style explicit caching: write 1.25x input), otherwise at the input price (implicit caching,
// as on the Gemini and NIM free tiers, which report no cache writes).
function callCost(prefix: number, cached: number, p: Prices): number {
  const fresh = Math.max(prefix - cached, 0);
  return fresh * perTok(p.cache_write > 0 ? p.cache_write : p.input) + cached * perTok(p.cache_read);
}

// Input-side cost of the next call and of the next H calls, staying vs switching. Output cost is
// assumed equal on both sides and left out (it does not depend on the cache).
export function estimate(pol: Policy, from: Tier, to: Tier, c: CacheState, now: number, growth = GROWTH): Estimate {
  const H = pol.rules.no_switch.step_down_horizon_calls;
  const P = c.prompt_tokens + growth;
  const warm = (t: Tier) => c.last_call_ms[t] > 0 && now - c.last_call_ms[t] < pol.models[t].cache_lifetime_s * 1000;
  const wf = warm(from), wt = from === to ? wf : warm(to);
  const pf = pol.models[from].price_per_mtok, pt = pol.models[to].price_per_mtok;
  const stayNext = callCost(P, wf ? c.prompt_tokens : 0, pf);
  const targetCached = wt ? Math.min(c.last_prompt[to], P) : 0;
  const switchNext = callCost(P, targetCached, pt);
  // after the first call, both sides re-read the prefix from cache and pay full price for GROWTH
  const steady = (p: Prices) => (H - 1) * callCost(P + growth, P, p);
  return {
    stay_next_usd: stayNext, switch_next_usd: switchNext,
    stay_horizon_usd: stayNext + steady(pf), switch_horizon_usd: switchNext + steady(pt),
    cache_warm_current: wf, cache_warm_target: wt, prefix_tokens: P, horizon_calls: H,
  };
}

export function decide(
  pol: Policy, current: Tier, advice: Advice, floorHit: string | undefined,
  refCostSoFar: number, turnsSinceSwitch: number, c: CacheState, now: number,
): Decision {
  let to: Tier = advice.tier;
  let rule = `engine: ${advice.reason}`;
  if (floorHit) { to = "high"; rule = current === "high" ? `floor '${floorHit}' holds high` : `floor '${floorHit}' (min tier high)`; }
  if (!floorHit && to === "high" && current === "low" && refCostSoFar > pol.ceilings.max_reference_cost_usd_per_task) {
    to = "low"; rule = `ceiling: reference cost ${refCostSoFar.toFixed(4)} > ${pol.ceilings.max_reference_cost_usd_per_task}, no step-up`;
  }
  // Every record carries stay vs switch, priced against the tier the decision would move to
  // (or, when nothing wants to move, against the other tier), so replay can test other thresholds.
  const other: Tier = current === "low" ? "high" : "low";
  const est = estimate(pol, current, to !== current ? to : other, c, now);
  if (to !== current && !floorHit && turnsSinceSwitch < pol.rules.no_switch.cooldown_turns_after_switch) {
    rule = `no-switch: cooldown (${turnsSinceSwitch} < ${pol.rules.no_switch.cooldown_turns_after_switch} turns since last switch); wanted ${to}`;
    to = current;
  } else if (to === "low" && current === "high" && pol.rules.no_switch.step_down_requires_saving_over_horizon && est.switch_horizon_usd >= est.stay_horizon_usd) {
    rule = `no-switch: stepping down does not pay within ${est.horizon_calls} calls (switch ${est.switch_horizon_usd.toExponential(3)} >= stay ${est.stay_horizon_usd.toExponential(3)})`;
    to = current;
  }
  return { from: current, to, switched: to !== current, rule, advice, floor: floorHit, estimate: est };
}
