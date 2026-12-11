// Two routing engines behind one interface. Own code. Engines only ADVISE; floors, ceilings and the
// no-switch rule are applied afterwards in decide.ts, so no engine (and no text in the task) can
// lower a floor. Neither engine reads the prompt text: they see only the session signals below.
import type { Policy, Tier } from "./policy.ts";

export type Features = {
  tier: Tier;                    // tier serving now
  errors_last3: number;          // tool results with an error among the last 3
  failing_tests_seen: boolean;   // a test run output showed failures since the last switch
  same_file_edits: number;       // edits to the most-edited file since the last switch
  turns_without_progress: number;// turns since the last successful edit/write
  clean_turns: number;           // consecutive turns with no tool error
};
export type Advice = { tier: Tier; confidence: number; reason: string };
export interface Engine { name: string; suggest(f: Features, p: Policy): Advice }

export const rulesEngine: Engine = {
  name: "rules",
  suggest(f, p) {
    const u = p.rules.step_up;
    if (f.errors_last3 >= u.errors_in_last_3_tool_results) return { tier: "high", confidence: 0.8, reason: `${f.errors_last3} errors in last 3 tool results` };
    if (f.same_file_edits >= u.same_file_edits) return { tier: "high", confidence: 0.7, reason: `same file edited ${f.same_file_edits} times` };
    if (f.failing_tests_seen && f.turns_without_progress >= u.failing_tests_and_turns_without_progress)
      return { tier: "high", confidence: 0.7, reason: `failing tests and ${f.turns_without_progress} turns without progress` };
    if (f.turns_without_progress >= u.turns_without_progress) return { tier: "high", confidence: 0.6, reason: `${f.turns_without_progress} turns without progress` };
    if (f.tier === "high" && f.clean_turns >= p.rules.step_down.clean_turns_on_high)
      return { tier: "low", confidence: 0.6, reason: `${f.clean_turns} clean turns on high` };
    return { tier: f.tier, confidence: 0.5, reason: "no rule fired" };
  },
};

export const scoreEngine: Engine = {
  name: "score",
  suggest(f, p) {
    const w = p.engine2_score.weights;
    const s =
      w.error_rate * Math.min(f.errors_last3 / 3, 1) +
      w.failing_tests * (f.failing_tests_seen ? 1 : 0) +
      w.same_file_edits * Math.min(f.same_file_edits / 4, 1) +
      w.no_progress * Math.min(f.turns_without_progress / 10, 1);
    const score = Math.round(s * 1000) / 1000;
    if (score >= p.engine2_score.step_up_at) return { tier: "high", confidence: score, reason: `score ${score} >= ${p.engine2_score.step_up_at}` };
    if (f.tier === "high" && score <= p.engine2_score.step_down_at && f.clean_turns >= p.engine2_score.step_down_clean_turns)
      return { tier: "low", confidence: 1 - score, reason: `score ${score} <= ${p.engine2_score.step_down_at} after ${f.clean_turns} clean turns` };
    return { tier: f.tier, confidence: 0.5, reason: `score ${score}: stay` };
  },
};

export function engineByName(name: string): Engine {
  if (name === "rules") return rulesEngine;
  if (name === "score") return scoreEngine;
  throw new Error(`unknown engine ${name}`);
}
