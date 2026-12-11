// routed-harness Pi extension, part 1: pacing + decision trace (used by every configuration).
// Own code. Loaded by harness/routed_pi.py with `--extension /tmp/routed-harness/router/index.ts`.
//
// What it does on every model call:
//  1. before_provider_request: waits, if needed, so the rolling 60-second window stays under the
//     provider's free-tier limits (requests/min and prompt tokens/min). Gemini counts cached tokens
//     toward its per-minute limit (finding, 11 Dec), so the window counts input + cacheRead + cacheWrite.
//  2. message_end: records the provider-reported usage of the call.
//  3. Writes one JSON line per event to /logs/agent/router/decisions.jsonl, which Harbor copies
//     into runs/<config>/<job>/<trial>/agent/router/.
// Routing (engines, floors, switch cost) is added in part 2; this file never rewrites the request.
import { appendFileSync, mkdirSync } from "node:fs";

const VERSION = "0.1.1";
const CONFIG = process.env.ROUTER_CONFIG ?? "unset";
const TPM = Number(process.env.PACE_TPM ?? "0"); // prompt tokens per rolling minute; 0 = no limit
const RPM = Number(process.env.PACE_RPM ?? "0"); // requests per rolling minute; 0 = no limit
const MAX_CALLS = Number(process.env.MAX_CALLS ?? "0"); // per-task call cap (policy ceiling); 0 = off
const OUT_DIR = process.env.ROUTER_TRACE_DIR ?? "/logs/agent/router";
const TRACE = `${OUT_DIR}/decisions.jsonl`;
const WINDOW_MS = 60_000;
const GROWTH = 2_000; // a call's prompt is usually the previous prompt plus the last tool result

type Slot = { t: number; tokens: number };

function log(rec: Record<string, unknown>): void {
  try {
    appendFileSync(TRACE, JSON.stringify({ ts: new Date().toISOString(), config: CONFIG, ...rec }) + "\n");
  } catch {
    /* tracing must never break a run */
  }
}

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

export default function (pi: any) {
  try {
    mkdirSync(OUT_DIR, { recursive: true });
  } catch {
    /* ignore */
  }
  const window: Slot[] = [];
  let lastPrompt = 0;
  let call = 0;
  let waitedTotal = 0;

  log({ kind: "plugin_loaded", version: VERSION, pace_tpm: TPM, pace_rpm: RPM, max_calls: MAX_CALLS });

  pi.on("before_provider_request", async (event: any, ctx: any) => {
    call += 1;
    const est =
      lastPrompt > 0 ? lastPrompt + GROWTH : Math.ceil(JSON.stringify(event?.payload ?? "").length / 4);
    let waited = 0;
    for (;;) {
      const now = Date.now();
      while (window.length && now - window[0].t > WINDOW_MS) window.shift();
      const tokens = window.reduce((s, w) => s + w.tokens, 0);
      const tokOk = !TPM || window.length === 0 || tokens + est <= TPM;
      const reqOk = !RPM || window.length + 1 <= RPM;
      if (tokOk && reqOk) break;
      const ms = Math.max(1_000, WINDOW_MS - (now - window[0].t) + 250);
      await sleep(ms);
      waited += ms;
    }
    window.push({ t: Date.now(), tokens: est });
    waitedTotal += waited;
    log({
      kind: "request",
      call,
      provider: ctx?.model?.provider,
      model: ctx?.model?.id,
      est_prompt_tokens: est,
      pace_wait_ms: waited,
    });
  });

  pi.on("message_end", async (event: any) => {
    const m = event?.message;
    if (!m || m.role !== "assistant") return;
    const u = m.usage ?? {};
    const prompt = (u.input ?? 0) + (u.cacheRead ?? 0) + (u.cacheWrite ?? 0);
    if (prompt > 0) {
      lastPrompt = prompt;
      const last = window[window.length - 1];
      if (last) last.tokens = prompt; // replace the estimate with the provider's count
    }
    log({
      kind: "response",
      call,
      provider: m.provider,
      model: m.model,
      usage: { input: u.input, cacheRead: u.cacheRead, cacheWrite: u.cacheWrite, output: u.output },
      stop_reason: m.stopReason,
      error: m.errorMessage ? String(m.errorMessage).slice(0, 300) : undefined,
    });
  });

  // Per-task ceiling: stop the run once it has used MAX_CALLS model calls (same mechanism as Harbor's
  // own max-turns extension, but without adding text to the prompt, so caching is unaffected).
  pi.on("turn_end", async (_event: any, ctx: any) => {
    if (MAX_CALLS && call >= MAX_CALLS) {
      log({ kind: "ceiling_reached", calls: call, max_calls: MAX_CALLS });
      ctx?.abort?.();
    }
  });

  pi.on("session_compact", async () => log({ kind: "compaction", note: "history rewritten: every model's cache is cold" }));
  pi.on("agent_end", async () => log({ kind: "run_end", calls: call, pace_wait_ms_total: waitedTotal }));
}
