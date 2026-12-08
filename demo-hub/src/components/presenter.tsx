import { useEffect, useMemo, useState } from "react";
import { ArrowLeft, ArrowRight, ChevronLeft, ChevronRight, Eye, EyeOff, LifeBuoy, MousePointerClick, Pause, Play, RotateCcw, Sparkles, Timer } from "lucide-react";
import { cn } from "@/lib/utils";
import { hrefFor } from "@/lib/route";
import { RUN_OF_SHOW_ID, getScript, scriptMinutes, type ScriptStep } from "@/data/scripts";
import { formatClock, plannedEnds, stepButtons } from "@/lib/presenter";
import { CopyButton, LaunchButton } from "./demo-ui";
import { NotFound } from "./pages";
import { VaDisclaimer } from "./va";

function isTyping(el: EventTarget | null): boolean {
    if (!(el instanceof HTMLElement)) return false;
    return el.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(el.tagName);
}

function QuestionRow({ step, index }: { step: ScriptStep; index: number }) {
    const [shown, setShown] = useState(false);
    const q = step.questions![index];
    return (
        <li className="rounded-lg border border-border bg-surface-2 p-3">
            <div className="font-mono-ui text-[11px] font-semibold text-muted-foreground">{q.target}</div>
            <div className="flex items-start gap-2">
                <div className="min-w-0 flex-1 text-[16px] text-foreground">“{q.text}”</div>
                <CopyButton text={q.text} />
            </div>
            {q.answer && (
                <div className="mt-2">
                    <button
                        type="button"
                        onClick={() => setShown((v) => !v)}
                        aria-expanded={shown}
                        className="inline-flex items-center gap-1.5 rounded-md border border-border px-2 py-1 text-[12px] font-semibold text-muted-foreground hover:bg-accent hover:text-foreground"
                    >
                        {shown ? <EyeOff size={13} aria-hidden /> : <Eye size={13} aria-hidden />}
                        {shown ? "Hide expected answer" : "Reveal expected answer"}
                    </button>
                    {shown && (
                        <p data-testid="expected-answer" className="mt-2 text-300 text-foreground">
                            <span className="font-semibold text-ok-fg">Expected: </span>
                            {q.answer}
                        </p>
                    )}
                </div>
            )}
        </li>
    );
}

export function PresenterPage({ id }: { id: string }) {
    const script = useMemo(() => getScript(id), [id]);
    const [index, setIndex] = useState(0);
    const [running, setRunning] = useState(false);
    const [elapsed, setElapsed] = useState(0);
    const last = (script?.steps.length ?? 1) - 1;

    useEffect(() => {
        if (!running) return;
        const t = setInterval(() => setElapsed((e) => e + 1), 1000);
        return () => clearInterval(t);
    }, [running]);

    useEffect(() => {
        const onKey = (e: KeyboardEvent) => {
            if (isTyping(e.target) || e.altKey || e.ctrlKey || e.metaKey) return;
            if (e.key === "ArrowRight") setIndex((i) => Math.min(last, i + 1));
            else if (e.key === "ArrowLeft") setIndex((i) => Math.max(0, i - 1));
        };
        window.addEventListener("keydown", onKey);
        return () => window.removeEventListener("keydown", onKey);
    }, [last]);

    if (!script) return <NotFound />;

    const step = script.steps[index];
    const total = scriptMinutes(script);
    const ends = plannedEnds(script);
    const behind = elapsed - ends[index] * 60;
    const pace = elapsed === 0 ? "Not started" : behind > 0 ? `Behind plan by ${formatClock(behind)}` : "On pace";
    const backHref = id === RUN_OF_SHOW_ID ? hrefFor({ page: "va" }) : hrefFor({ page: "demo", slug: id });
    const buttons = stepButtons(script, step);
    const progress = Math.round(((index + 1) / script.steps.length) * 100);
    const segmentChanged = step.segment && step.segment !== script.steps[index - 1]?.segment;

    return (
        <section aria-label="Presenter mode" data-testid="presenter" className="max-w-6xl">
            <a href={backHref} className="mb-3 inline-flex items-center gap-1 text-300 font-semibold text-brand-foreground hover:underline">
                <ArrowLeft size={14} aria-hidden /> {id === RUN_OF_SHOW_ID ? "VA Mission" : "Demo details"}
            </a>
            <div className="mb-3 flex flex-wrap items-center gap-x-4 gap-y-2">
                <h1 className="text-page-title text-emphasis-foreground">
                    {script.title}
                    <span className="ml-2 text-300 font-medium text-muted-foreground">presenter</span>
                </h1>
                <span className="rounded border border-border bg-surface-2 px-2 py-0.5 font-mono-ui text-[11px] text-muted-foreground">
                    {script.authored ? "Authored script" : "Derived from the demo card"}
                </span>
            </div>
            {script.disclaimer && <VaDisclaimer />}

            <div className="mb-4 rounded-xl border border-border bg-card p-3">
                <div className="flex flex-wrap items-center gap-3">
                    <Timer size={16} aria-hidden className="text-muted-foreground" />
                    <span data-testid="timer" className="font-mono-ui text-[20px] font-semibold tabular-nums text-emphasis-foreground">
                        {formatClock(elapsed)} <span className="text-muted-foreground">/ {formatClock(total * 60)}</span>
                    </span>
                    <span data-testid="pace" className={cn("text-300 font-semibold", behind > 0 && elapsed > 0 ? "text-warn-fg" : "text-muted-foreground")}>
                        {pace}
                    </span>
                    <div className="ml-auto flex items-center gap-2">
                        <button
                            type="button"
                            onClick={() => setRunning((r) => !r)}
                            className="inline-flex items-center gap-1.5 rounded-lg border border-border px-3 py-1.5 text-300 font-semibold hover:bg-accent"
                        >
                            {running ? <Pause size={14} aria-hidden /> : <Play size={14} aria-hidden />}
                            {running ? "Pause" : elapsed > 0 ? "Resume" : "Start timer"}
                        </button>
                        <button
                            type="button"
                            onClick={() => {
                                setRunning(false);
                                setElapsed(0);
                            }}
                            aria-label="Reset timer"
                            className="rounded-lg border border-border p-1.5 text-muted-foreground hover:bg-accent"
                        >
                            <RotateCcw size={14} aria-hidden />
                        </button>
                    </div>
                </div>
                <div
                    role="progressbar"
                    aria-label="Script progress"
                    aria-valuemin={0}
                    aria-valuemax={script.steps.length}
                    aria-valuenow={index + 1}
                    className="mt-3 h-2 overflow-hidden rounded-full bg-surface-2"
                >
                    <div className="h-full bg-signal transition-all" style={{ width: `${progress}%` }} />
                </div>
                <div className="mt-1 font-mono-ui text-[11px] text-muted-foreground">
                    Step {index + 1} of {script.steps.length}, {total} min planned. Arrow keys move between steps.
                </div>
            </div>

            <div className="grid grid-cols-1 gap-4 lg:grid-cols-[260px_minmax(0,1fr)]">
                <aside className="space-y-3">
                    <nav aria-label="Steps" className="rounded-xl border border-border bg-card p-2">
                        <ol className="space-y-0.5">
                            {script.steps.map((s, i) => (
                                <li key={s.id}>
                                    {s.segment && s.segment !== script.steps[i - 1]?.segment && (
                                        <div className="px-2 pb-0.5 pt-2 font-mono-ui text-[11px] font-semibold uppercase text-muted-foreground">{s.segment}</div>
                                    )}
                                    <button
                                        type="button"
                                        onClick={() => setIndex(i)}
                                        aria-current={i === index ? "step" : undefined}
                                        className={cn(
                                            "flex w-full items-start gap-2 rounded-lg px-2 py-1.5 text-left text-[13px]",
                                            i === index ? "bg-accent font-semibold text-emphasis-foreground" : "text-foreground hover:bg-accent",
                                        )}
                                    >
                                        <span className="font-mono-ui text-[11px] tabular-nums text-muted-foreground">{i + 1}</span>
                                        <span className="min-w-0 flex-1">{s.title}</span>
                                        <span className="font-mono-ui text-[11px] text-muted-foreground">{s.minutes}m</span>
                                    </button>
                                </li>
                            ))}
                        </ol>
                    </nav>
                    <details className="rounded-xl border border-border bg-card p-3" open={index === 0}>
                        <summary className="cursor-pointer text-300 font-semibold text-emphasis-foreground">Setup checklist</summary>
                        <ul className="mt-2 space-y-1.5">
                            {script.setup.map((item) => (
                                <li key={item}>
                                    <label className="flex items-start gap-2 text-[13px] text-foreground">
                                        <input type="checkbox" className="mt-1" />
                                        <span>{item}</span>
                                    </label>
                                </li>
                            ))}
                        </ul>
                    </details>
                    {script.keyNumbers.length > 0 && (
                        <details className="rounded-xl border border-border bg-card p-3" open>
                            <summary className="cursor-pointer text-300 font-semibold text-emphasis-foreground">Key numbers</summary>
                            <dl className="mt-2 space-y-1.5 text-[13px]">
                                {script.keyNumbers.map((k) => (
                                    <div key={k.label}>
                                        <dt className="text-muted-foreground">{k.label}</dt>
                                        <dd className="font-semibold text-foreground">{k.value}</dd>
                                    </div>
                                ))}
                            </dl>
                        </details>
                    )}
                </aside>

                <article aria-label={`Step ${index + 1}: ${step.title}`} data-testid="step" className="rounded-xl border border-border bg-card p-5 sm:p-6">
                    {segmentChanged && <div className="mb-1 font-mono-ui text-[12px] font-semibold uppercase text-signal-foreground">{step.segment}</div>}
                    <div className="mb-3 flex flex-wrap items-baseline gap-3">
                        <h2 data-testid="step-title" className="text-[26px] font-bold leading-tight text-emphasis-foreground">
                            {step.title}
                        </h2>
                        <span className="font-mono-ui text-[13px] text-muted-foreground">{step.minutes} min, ends at {ends[index]} min</span>
                    </div>

                    <p data-testid="talk-track" className="mb-5 text-[22px] leading-relaxed text-foreground">
                        {step.talk}
                    </p>

                    <h3 className="mb-2 flex items-center gap-2 text-400 font-semibold text-emphasis-foreground">
                        <MousePointerClick size={16} aria-hidden /> Click path
                    </h3>
                    <ol className="mb-3 list-decimal space-y-1 pl-6 text-[16px] text-foreground">
                        {step.click.map((c) => (
                            <li key={c}>{c}</li>
                        ))}
                    </ol>
                    {(buttons.length > 0 || (step.links?.length ?? 0) > 0) && (
                        <div className="mb-5 flex flex-wrap gap-2">
                            {buttons.map((b) => (
                                <LaunchButton key={`${b.label}-${b.url ?? "missing"}`} button={b} />
                            ))}
                            {step.links?.map((l) => (
                                <a
                                    key={l.href}
                                    href={l.href}
                                    className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-card px-3 py-2 text-300 font-semibold text-foreground hover:border-brand-foreground hover:bg-accent"
                                >
                                    {l.label} <ArrowRight size={13} aria-hidden className="opacity-60" />
                                </a>
                            ))}
                        </div>
                    )}

                    {step.wow && (
                        <div data-testid="wow" className="mb-4 flex gap-2 rounded-xl border border-signal bg-surface-2 p-3 text-[16px] text-foreground">
                            <Sparkles size={18} aria-hidden className="mt-0.5 shrink-0 text-signal-foreground" />
                            <span>
                                <span className="font-semibold">Wow moment: </span>
                                {step.wow}
                            </span>
                        </div>
                    )}
                    {step.caution && (
                        <div className="mb-4 rounded-xl border border-warn-border bg-warn-bg p-3 text-300 text-warn-fg">
                            <span className="font-semibold">Say it this way: </span>
                            {step.caution}
                        </div>
                    )}

                    {step.questions && step.questions.length > 0 && (
                        <>
                            <h3 className="mb-2 text-400 font-semibold text-emphasis-foreground">Questions to ask</h3>
                            <ul className="mb-4 space-y-2">
                                {step.questions.map((q, i) => (
                                    <QuestionRow key={`${step.id}-${q.text}`} step={step} index={i} />
                                ))}
                            </ul>
                        </>
                    )}

                    {step.fallback && (
                        <details className="mb-2 rounded-xl border border-border bg-surface-2 p-3">
                            <summary className="flex cursor-pointer items-center gap-2 text-300 font-semibold text-emphasis-foreground">
                                <LifeBuoy size={15} aria-hidden /> If it goes wrong
                            </summary>
                            <p data-testid="fallback" className="mt-2 text-300 text-foreground">
                                {step.fallback}
                            </p>
                        </details>
                    )}

                    <div className="mt-6 flex items-center justify-between gap-3 border-t border-border pt-4">
                        <button
                            type="button"
                            onClick={() => setIndex((i) => Math.max(0, i - 1))}
                            disabled={index === 0}
                            className="inline-flex items-center gap-1.5 rounded-lg border border-border px-4 py-2 text-300 font-semibold hover:bg-accent disabled:cursor-not-allowed disabled:opacity-40"
                        >
                            <ChevronLeft size={16} aria-hidden /> Previous
                        </button>
                        <button
                            type="button"
                            onClick={() => setIndex((i) => Math.min(last, i + 1))}
                            disabled={index === last}
                            className="inline-flex items-center gap-1.5 rounded-lg border border-brand bg-brand px-4 py-2 text-300 font-semibold text-on-brand hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-40"
                        >
                            Next <ChevronRight size={16} aria-hidden />
                        </button>
                    </div>
                </article>
            </div>
        </section>
    );
}
