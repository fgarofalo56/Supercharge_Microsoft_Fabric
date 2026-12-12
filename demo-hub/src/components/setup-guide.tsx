import { useCallback, useState } from "react";
import { AlertTriangle, ArrowLeft, CheckCircle2, Clock, ExternalLink, FolderOpen, Laptop, ListChecks, RotateCcw, ShieldCheck } from "lucide-react";
import { cn } from "@/lib/utils";
import { hrefFor } from "@/lib/route";
import { itemLink, workspaceLink } from "@/data/catalog";
import { getDemo } from "@/data/demos";
import { getSetupGuide, guideStepIds, type SetupCode, type SetupStep } from "@/data/setup-guides";
import { CopyButton, StatusBadge } from "./demo-ui";
import { NotFound } from "./pages";

const STORAGE_PREFIX = "setup:";

function readDone(slug: string): string[] {
    try {
        const raw = window.localStorage.getItem(STORAGE_PREFIX + slug);
        const parsed: unknown = raw ? JSON.parse(raw) : [];
        return Array.isArray(parsed) ? parsed.filter((x): x is string => typeof x === "string") : [];
    } catch {
        return [];
    }
}

function writeDone(slug: string, ids: string[]): void {
    try {
        if (ids.length) window.localStorage.setItem(STORAGE_PREFIX + slug, JSON.stringify(ids));
        else window.localStorage.removeItem(STORAGE_PREFIX + slug);
    } catch {
        // Storage blocked (private mode): progress just isn't remembered.
    }
}

/** Ticked step ids for one guide, persisted in localStorage under `setup:<slug>`. */
function useSetupProgress(slug: string) {
    const [done, setDone] = useState<string[]>(() => readDone(slug));
    const toggle = useCallback(
        (id: string) =>
            setDone((prev) => {
                const next = prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id];
                writeDone(slug, next);
                return next;
            }),
        [slug],
    );
    const reset = useCallback(() => {
        writeDone(slug, []);
        setDone([]);
    }, [slug]);
    return { done, toggle, reset };
}

const LANG_LABEL: Record<SetupCode["lang"], string> = {
    bash: "Azure CLI (bash)",
    powershell: "PowerShell",
    kql: "KQL",
    sql: "T-SQL",
    json: "JSON",
    python: "Python",
};

function CodeBlock({ code }: { code: SetupCode }) {
    return (
        <figure className="overflow-hidden rounded-lg border border-border bg-surface-2">
            <figcaption className="flex items-center gap-2 border-b border-border px-3 py-1.5">
                <span className="rounded border border-border bg-card px-1.5 py-0.5 font-mono-ui text-[11px] font-semibold text-muted-foreground">
                    {LANG_LABEL[code.lang]}
                </span>
                <span className="min-w-0 flex-1 truncate text-[12px] font-semibold text-foreground">{code.label}</span>
                <CopyButton text={code.text} label={`Copy ${code.label}`} />
            </figcaption>
            <pre className="overflow-x-auto p-3 font-mono-ui text-[12px] leading-relaxed text-foreground">
                <code>{code.text}</code>
            </pre>
        </figure>
    );
}

function StepBody({ step, workspace }: { step: SetupStep; workspace: string }) {
    const opens = (step.open ?? []).map((o) => ({ ...o, url: itemLink(workspace, o.name, o.type) }));
    return (
        <div className="space-y-3">
            {step.body.map((p) => (
                <p key={p} className="text-300 text-foreground">
                    {p}
                </p>
            ))}
            {(step.where || step.links?.length || opens.length > 0) && (
                <div className="flex flex-wrap gap-2">
                    {step.where && (
                        <a
                            href={step.where.href}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 rounded-md border border-border bg-card px-2 py-1 text-[12px] font-semibold text-brand-foreground hover:bg-accent"
                        >
                            {step.where.label} <ExternalLink size={12} aria-hidden />
                        </a>
                    )}
                    {opens.map((o) =>
                        o.url ? (
                            <a
                                key={o.label}
                                href={o.url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="inline-flex items-center gap-1 rounded-md border border-signal bg-card px-2 py-1 text-[12px] font-semibold text-emphasis-foreground hover:bg-accent"
                            >
                                {o.label} <ExternalLink size={12} aria-hidden />
                            </a>
                        ) : (
                            <span key={o.label} className="rounded-md border border-dashed border-border px-2 py-1 text-[12px] text-muted-foreground">
                                {o.label} (not in this tenant)
                            </span>
                        ),
                    )}
                    {step.links?.map((l) => (
                        <a
                            key={l.href}
                            href={l.href}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 rounded-md border border-border px-2 py-1 text-[12px] font-semibold text-brand-foreground hover:bg-accent"
                        >
                            {l.label} <ExternalLink size={12} aria-hidden />
                        </a>
                    ))}
                </div>
            )}
            {step.code?.map((c) => <CodeBlock key={c.label} code={c} />)}
        </div>
    );
}

export function SetupGuidePage({ slug }: { slug: string }) {
    const guide = getSetupGuide(slug);
    const demo = getDemo(slug);
    const { done, toggle, reset } = useSetupProgress(slug);
    if (!guide || !demo) return <NotFound />;

    const ids = guideStepIds(guide);
    const doneCount = ids.filter((id) => done.includes(id)).length;
    const pct = Math.round((doneCount / ids.length) * 100);
    const wsUrl = workspaceLink(demo.workspace);
    const card = "rounded-xl border border-border bg-card p-5";

    return (
        <article className="max-w-5xl">
            <a
                href={hrefFor({ page: "demo", slug })}
                className="mb-4 inline-flex items-center gap-1 text-300 font-semibold text-brand-foreground hover:underline"
            >
                <ArrowLeft size={14} aria-hidden /> {demo.title}
            </a>
            <div className="mb-2 flex flex-wrap items-center gap-3">
                <h1 className="text-page-title text-emphasis-foreground">Setup guide: {guide.title}</h1>
                <StatusBadge status={demo.status} />
            </div>
            <p className="mb-4 max-w-3xl text-300 text-foreground">{guide.summary}</p>

            <div className="mb-5 flex flex-wrap items-center gap-2 text-[12px]">
                <span className="inline-flex items-center gap-1 rounded border border-border bg-surface-2 px-2 py-0.5 font-mono-ui text-muted-foreground">
                    <Clock size={12} aria-hidden /> ~{guide.minutes} min
                </span>
                <span className="rounded border border-border bg-surface-2 px-2 py-0.5 font-mono-ui text-muted-foreground">Workspace: {demo.workspace}</span>
                {wsUrl && (
                    <a
                        href={wsUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 rounded-md border border-signal bg-surface-2 px-2 py-0.5 font-semibold text-emphasis-foreground hover:bg-accent"
                    >
                        <FolderOpen size={12} aria-hidden /> Open workspace
                    </a>
                )}
            </div>

            <div className={cn(card, "mb-6")}>
                <div className="mb-2 flex items-center justify-between gap-3">
                    <span className="text-300 font-semibold text-emphasis-foreground" data-testid="setup-progress">
                        {doneCount} of {ids.length} steps done
                    </span>
                    {doneCount > 0 && (
                        <button
                            type="button"
                            onClick={reset}
                            className="inline-flex items-center gap-1 rounded-md border border-border px-2 py-1 text-[12px] font-semibold text-muted-foreground hover:bg-accent"
                        >
                            <RotateCcw size={12} aria-hidden /> Reset
                        </button>
                    )}
                </div>
                <div
                    className="h-2 overflow-hidden rounded-full bg-surface-2"
                    role="progressbar"
                    aria-label="Setup progress"
                    aria-valuemin={0}
                    aria-valuemax={100}
                    aria-valuenow={pct}
                >
                    <div className="h-full rounded-full bg-signal transition-all" style={{ width: `${pct}%` }} />
                </div>
                <p className="mt-2 text-[12px] text-muted-foreground">Progress is saved in this browser only.</p>
            </div>

            <section className={cn(card, "mb-6")}>
                <h2 className="mb-3 flex items-center gap-2 text-400 font-semibold text-emphasis-foreground">
                    <ListChecks size={16} aria-hidden /> Before you start
                </h2>
                <ul className="list-disc space-y-1.5 pl-5 text-300 text-foreground">
                    {guide.prerequisites.map((p) => (
                        <li key={p}>{p}</li>
                    ))}
                </ul>
            </section>

            <ol className="mb-6 space-y-4">
                {[...guide.steps, guide.verify].map((step, i) => {
                    const isVerify = step === guide.verify;
                    const checked = done.includes(step.id);
                    return (
                        <li key={step.id} className={cn(card, checked && "border-ok-border")} data-testid={`setup-step-${step.id}`}>
                            <div className="mb-3 flex flex-wrap items-start gap-3">
                                <span
                                    className={cn(
                                        "grid h-7 w-7 shrink-0 place-items-center rounded-full border font-mono-ui text-[12px] font-semibold",
                                        checked ? "border-ok-border bg-ok-bg text-ok-fg" : "border-border bg-surface-2 text-muted-foreground",
                                    )}
                                    aria-hidden
                                >
                                    {checked ? <CheckCircle2 size={15} /> : isVerify ? <ShieldCheck size={15} /> : i + 1}
                                </span>
                                <h3 className="min-w-0 flex-1 text-400 font-semibold text-emphasis-foreground">
                                    {isVerify ? `Verify: ${step.title}` : step.title}
                                </h3>
                                {step.laptopOnly && (
                                    <span
                                        title="This step calls the Fabric REST API. With tenant-level Private Link on, a Spark notebook gets 403 for that, so run it from a laptop."
                                        className="inline-flex items-center gap-1 rounded-full border border-info-border bg-info-bg px-2 py-0.5 text-[11px] font-semibold text-info-fg"
                                    >
                                        <Laptop size={12} aria-hidden /> Run from a laptop
                                    </span>
                                )}
                                <label className="inline-flex cursor-pointer items-center gap-1.5 text-[12px] font-semibold text-muted-foreground">
                                    <input type="checkbox" checked={checked} onChange={() => toggle(step.id)} className="h-4 w-4 accent-current" />
                                    Done
                                </label>
                            </div>
                            <StepBody step={step} workspace={demo.workspace} />
                        </li>
                    );
                })}
            </ol>

            <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
                {guide.gotchas.length > 0 && (
                    <section className={card}>
                        <h2 className="mb-3 flex items-center gap-2 text-400 font-semibold text-emphasis-foreground">
                            <AlertTriangle size={16} aria-hidden /> Gotchas
                        </h2>
                        <ul className="list-disc space-y-1.5 pl-5 text-300 text-foreground">
                            {guide.gotchas.map((g) => (
                                <li key={g}>{g}</li>
                            ))}
                        </ul>
                    </section>
                )}
                <section className={card}>
                    <h2 className="mb-3 flex items-center gap-2 text-400 font-semibold text-emphasis-foreground">
                        <ExternalLink size={16} aria-hidden /> Sources
                    </h2>
                    <ul className="space-y-1.5 text-300">
                        {guide.sources.map((s) => (
                            <li key={s.href}>
                                <a href={s.href} target="_blank" rel="noopener noreferrer" className="font-semibold text-brand-foreground hover:underline">
                                    {s.label}
                                </a>
                            </li>
                        ))}
                    </ul>
                </section>
            </div>
        </article>
    );
}
