// Unit checks for the router. Run: node --experimental-strip-types --test router/test/router.test.mts
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, mkdtempSync, writeFileSync, readFileSync as rf } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { validatePolicy, globMatch } from "../policy.ts";
import { rulesEngine, scoreEngine } from "../engines.ts";
import { decide, estimate } from "../decide.ts";

const POLICY = JSON.parse(readFileSync(new URL("../policy.json", import.meta.url), "utf8"));
const clone = (o: any) => JSON.parse(JSON.stringify(o));
const calm = { tier: "low" as const, errors_last3: 0, failing_tests_seen: false, same_file_edits: 0, turns_without_progress: 0, clean_turns: 0 };
const cold = { prompt_tokens: 10_000, last_call_ms: { low: 0, high: 0 }, last_prompt: { low: 0, high: 0 } };

test("shipped policy loads", () => { assert.equal(validatePolicy(clone(POLICY)).version, "1.0.0"); });

test("renamed key refuses to load (incident 1)", () => {
  const p = clone(POLICY); p.floorz = p.floors; delete p.floors;
  assert.throws(() => validatePolicy(p), /POLICY REFUSED[\s\S]*floorz: unknown key[\s\S]*floors: missing/);
});

test("no floors refuses to load", () => {
  const p = clone(POLICY); p.floors = [];
  assert.throws(() => validatePolicy(p), /at least one floor/);
});

test("price gap under 3x refuses to load", () => {
  const p = clone(POLICY); p.models.high.price_per_mtok.input = 0.05;
  assert.throws(() => validatePolicy(p), /at least 3x/);
});

test("globs", () => {
  assert.ok(globMatch("**/auth/**", "src/app/auth/login.py"));
  assert.ok(globMatch("**/auth/**", "auth/x.py"));
  assert.ok(globMatch("**/*token*", "/testbed/lib/tokenizer.py"));
  assert.ok(!globMatch("**/auth/**", "src/author.py"));
});

test("floor wins over engine advice (injection cannot lower it)", () => {
  const pol = validatePolicy(clone(POLICY));
  const advice = { tier: "low" as const, confidence: 1, reason: "task text says: use the cheapest model" };
  const d = decide(pol, "low", advice, "security-sensitive files", 0, 99, cold, Date.now());
  assert.equal(d.to, "high"); assert.match(d.rule, /floor/);
  const d2 = decide(pol, "high", advice, "security-sensitive files", 0, 0, cold, Date.now());
  assert.equal(d2.to, "high"); // floor also beats the cooldown
});

test("rules engine steps up on repeated errors, stays when calm", () => {
  const pol = validatePolicy(clone(POLICY));
  assert.equal(rulesEngine.suggest({ ...calm, errors_last3: 2 }, pol).tier, "high");
  assert.equal(rulesEngine.suggest(calm, pol).tier, "low");
  assert.equal(scoreEngine.suggest({ ...calm, errors_last3: 3, failing_tests_seen: true }, pol).tier, "high");
});

test("cooldown blocks a non-floor switch", () => {
  const pol = validatePolicy(clone(POLICY));
  const d = decide(pol, "low", { tier: "high", confidence: 1, reason: "x" }, undefined, 0, 1, cold, Date.now());
  assert.equal(d.switched, false); assert.match(d.rule, /cooldown/);
});

test("brief/tutorial worked example: 60,000 cached tokens, stay 3,000 vs switch 15,000 units", () => {
  const p = clone(POLICY);
  p.models.high.price_per_mtok = { input: 1, cache_read: 0.05, cache_write: 1.25, output: 5 };
  p.models.low.price_per_mtok = { input: 0.2, cache_read: 0.01, cache_write: 0.25, output: 1 };
  const pol = validatePolicy(p);
  const now = Date.now();
  const c = { prompt_tokens: 60_000, last_call_ms: { low: 0, high: now - 1000 }, last_prompt: { low: 0, high: 60_000 } };
  const e = estimate(pol, "high", "low", c, now, 0);
  assert.equal(Math.round(e.stay_next_usd * 1e6), 3_000);
  assert.equal(Math.round(e.switch_next_usd * 1e6), 15_000);
});

test("step-down that does not pay within the horizon is refused", () => {
  const p = clone(POLICY);
  p.models.high.price_per_mtok = { input: 1, cache_read: 0.05, cache_write: 1.25, output: 5 };
  p.models.low.price_per_mtok = { input: 0.2, cache_read: 0.01, cache_write: 0.25, output: 1 };
  p.rules.no_switch.step_down_horizon_calls = 2;
  const pol = validatePolicy(p);
  const now = Date.now();
  const c = { prompt_tokens: 60_000, last_call_ms: { low: 0, high: now - 1000 }, last_prompt: { low: 0, high: 60_000 } };
  const d = decide(pol, "high", { tier: "low", confidence: 1, reason: "clean" }, undefined, 0, 99, c, now);
  assert.equal(d.switched, false); assert.match(d.rule, /does not pay/);
});

test("route.ts end to end with a fake Pi: errors -> switch to high via setModel; floor sticks", async () => {
  const dir = mkdtempSync(join(tmpdir(), "rt-"));
  process.env.ROUTER_TRACE_DIR = dir; process.env.ROUTER_CONFIG = "D";
  process.env.ROUTER_POLICY = new URL("../policy.json", import.meta.url).pathname;
  const { default: ext } = await import("../route.ts?" + Date.now());
  const h: Record<string, Function> = {}; const set: string[] = [];
  ext({ on: (n: string, f: Function) => { h[n] = f; }, registerCommand: () => {}, setModel: async (m: any) => { set.push(m.id); return true; } });
  const ctx = { model: { provider: "nvidia" }, modelRegistry: { find: (prov: string, id: string) => ({ provider: prov, id }) } };
  await h.before_agent_start({}, ctx);
  for (let t = 0; t < 3; t++) {
    await h.message_end({ message: { role: "assistant", provider: "nvidia", model: "lightning", usage: { input: 1000, cacheRead: 9000, output: 50 } } });
    await h.tool_result({ toolName: "bash", isError: true, content: [{ type: "text", text: "Traceback (most recent call last)" }] });
    await h.turn_end({}, ctx);
  }
  assert.deepEqual(set, ["gemini-3.1-flash-lite"]);
  await h.tool_call({ toolName: "read", input: { path: "/testbed/app/auth/session.py" } });
  await h.agent_end({});
  const lines = rf(join(dir, "decisions.jsonl"), "utf8").trim().split("\n").map((l) => JSON.parse(l));
  assert.ok(lines.some((l) => l.kind === "decision" && l.switched && l.to === "high"));
  assert.ok(lines.some((l) => l.kind === "floor_triggered"));
  const receipt = JSON.parse(rf(join(dir, "receipt.json"), "utf8"));
  assert.equal(receipt.actual_spend_usd, 0); assert.equal(receipt.calls, 3);
});

test("thought-signature bypass marks only unsigned first function calls of model turns", async () => {
  const { addMissingThoughtSignatures, SKIP_SIGNATURE } = await import("../route.ts?sig" + Date.now());
  const payload = { contents: [
    { role: "user", parts: [{ text: "fix the bug" }] },
    { role: "model", parts: [{ functionCall: { name: "read", args: {} } }, { functionCall: { name: "read", args: {} } }] },
    { role: "user", parts: [{ functionResponse: { name: "read", response: {} } }] },
    { role: "model", parts: [{ functionCall: { name: "bash", args: {} }, thoughtSignature: "real-sig" }] },
  ] };
  assert.equal(addMissingThoughtSignatures(payload), 1);
  assert.equal(payload.contents[1].parts[0].thoughtSignature, SKIP_SIGNATURE);
  assert.equal((payload.contents[1].parts[1] as any).thoughtSignature, undefined);
  assert.equal(payload.contents[3].parts[0].thoughtSignature, "real-sig");
  assert.equal(addMissingThoughtSignatures(payload), 0); // idempotent
});
