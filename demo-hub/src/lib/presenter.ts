// Pure helpers for the presenter view.

import { getDemo, resolveButtons, type ResolvedButton } from "@/data/demos";
import type { DemoScript, ScriptStep } from "@/data/scripts";

export function formatClock(totalSeconds: number): string {
    const s = Math.max(0, Math.round(totalSeconds));
    return `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
}

/** Buttons of the card a step points at, narrowed to the labels the step names. */
export function stepButtons(script: DemoScript, step: ScriptStep): ResolvedButton[] {
    const demo = getDemo(step.demo ?? script.id);
    if (!demo || !step.open) return [];
    const all = resolveButtons(demo).filter((b) => !b.missing);
    return step.open.flatMap((label) => all.filter((b) => b.label === label));
}

/** Where each step ends on the plan, in minutes. */
export function plannedEnds(script: DemoScript): number[] {
    let t = 0;
    return script.steps.map((s) => (t += s.minutes));
}
