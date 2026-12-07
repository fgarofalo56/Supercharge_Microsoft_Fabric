import {
    AppWindow,
    ArrowRight,
    ArrowUpRight,
    BarChart3,
    Bot,
    BrainCircuit,
    Cloud,
    Copy,
    Cpu,
    Database,
    FlaskConical,
    Activity,
    Layers,
    Link2Off,
    MessagesSquare,
    Network,
    Radio,
    Route,
    Share2,
    Snowflake,
    Sparkles,
    Warehouse,
    Workflow,
    type LucideIcon,
} from "lucide-react";
import { hrefFor } from "@/lib/route";
import { allCapabilities, capabilityGroups, resolveCapabilityLink, type Capability, type CapabilityIcon } from "@/data/capabilities";
import { getJourney, journeys, resolveJourney, type Journey } from "@/data/journeys";
import { demoReadiness } from "@/data/demos";
import { VaDisclaimer } from "./va";
import { ReadinessBadge } from "./demo-ui";

const CAP_ICON: Record<CapabilityIcon, LucideIcon> = {
    lakehouse: Database,
    warehouse: Warehouse,
    spark: Cpu,
    realtime: Radio,
    science: FlaskConical,
    bi: BarChart3,
    mlv: Layers,
    ontology: Network,
    monitor: Activity,
    app: AppWindow,
    agent: Bot,
    copilot: Sparkles,
    foundry: BrainCircuit,
    teams: MessagesSquare,
    cloud: Cloud,
    snowflake: Snowflake,
    databricks: Layers,
    mirror: Copy,
    shortcut: Share2,
};

function CapabilityTile({ cap }: { cap: Capability }) {
    const target = resolveCapabilityLink(cap.link);
    const Icon = CAP_ICON[cap.icon];
    const body = (
        <>
            <div className="mb-2 flex items-center justify-between gap-2">
                <span className="grid h-8 w-8 place-items-center rounded-lg border border-border bg-surface-2 text-signal-foreground">
                    <Icon size={16} aria-hidden />
                </span>
                <span className="inline-flex items-center gap-1 font-mono-ui text-[11px] text-muted-foreground">
                    {target?.kind === "demo" ? "demo" : "docs"}
                    {target?.kind === "doc" ? <ArrowUpRight size={12} aria-hidden /> : <ArrowRight size={12} aria-hidden />}
                </span>
            </div>
            <div className="mb-1 text-300 font-semibold text-emphasis-foreground group-hover:text-brand-foreground">{cap.title}</div>
            <p className="text-[13px] leading-snug text-muted-foreground">{cap.blurb}</p>
            {target?.kind === "demo" && <p className="mt-2 truncate font-mono-ui text-[11px] text-signal-foreground">{target.title}</p>}
        </>
    );
    const cls = "group flex flex-col rounded-xl border border-border bg-card p-4 transition-colors hover:border-brand-foreground/60";
    if (!target) {
        return (
            <div className={`${cls} border-dashed`} aria-disabled="true">
                {body}
                <p className="mt-2 inline-flex items-center gap-1 font-mono-ui text-[11px] text-bad-fg">
                    <Link2Off size={11} aria-hidden /> link missing
                </p>
            </div>
        );
    }
    if (target.kind === "demo") {
        return (
            <a href={hrefFor({ page: "demo", slug: target.slug, from: "capabilities" })} className={cls}>
                {body}
            </a>
        );
    }
    return (
        <a href={target.url} target="_blank" rel="noopener noreferrer" className={cls}>
            {body}
        </a>
    );
}

export function CapabilityMap() {
    return (
        <div className="space-y-8">
            {capabilityGroups.map((g) => (
                <section key={g.id} aria-labelledby={`cap-${g.id}`}>
                    <div className="mb-3 flex flex-wrap items-baseline gap-x-3 gap-y-1">
                        <h2 id={`cap-${g.id}`} className="text-500 font-semibold text-emphasis-foreground">
                            {g.title}
                        </h2>
                        <p className="text-300 text-muted-foreground">{g.blurb}</p>
                    </div>
                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-3">
                        {g.tiles.map((t) => (
                            <CapabilityTile key={t.id} cap={t} />
                        ))}
                    </div>
                </section>
            ))}
        </div>
    );
}

export function CapabilityMapPage() {
    return (
        <>
            <div className="mb-6">
                <h1 className="text-page-title text-emphasis-foreground">Capability map</h1>
                <p className="mt-1 max-w-3xl text-page-subtitle text-muted-foreground">
                    {allCapabilities.length} capabilities across Fabric, Azure AI and other clouds. Each tile opens a demo from this tenant or the matching documentation.
                </p>
            </div>
            <CapabilityMap />
        </>
    );
}

// ---------------- Journeys ----------------

export function JourneyCard({ journey }: { journey: Journey }) {
    return (
        <a
            href={hrefFor({ page: "journey", id: journey.id })}
            className="group flex flex-col rounded-xl border border-border bg-card p-5 transition-colors hover:border-brand-foreground/60"
        >
            <div className="mb-3 flex items-center justify-between">
                <span className="grid h-9 w-9 place-items-center rounded-lg border border-border bg-surface-2 text-signal-foreground">
                    <Route size={18} aria-hidden />
                </span>
                <span className="font-mono-ui text-[11px] text-muted-foreground">{journey.steps.length} steps</span>
            </div>
            <div className="mb-1 text-400 font-semibold text-emphasis-foreground group-hover:text-brand-foreground">{journey.title}</div>
            <p className="mb-3 flex-1 text-300 text-muted-foreground">{journey.tagline}</p>
            <p className="font-mono-ui text-[11px] text-muted-foreground">For: {journey.audience}</p>
        </a>
    );
}

export function JourneysPage() {
    return (
        <>
            <div className="mb-6">
                <h1 className="text-page-title text-emphasis-foreground">Guided journeys</h1>
                <p className="mt-1 max-w-3xl text-page-subtitle text-muted-foreground">
                    Ordered walkthroughs that move through several demos to tell one story. Each step opens the demo in this hub.
                </p>
            </div>
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
                {journeys.map((j) => (
                    <JourneyCard key={j.id} journey={j} />
                ))}
            </div>
        </>
    );
}

export function JourneyPage({ id }: { id: string }) {
    const journey = getJourney(id);
    if (!journey) {
        return (
            <div className="py-20 text-center text-300 text-muted-foreground">
                That journey does not exist.{" "}
                <a className="text-brand-foreground underline" href={hrefFor({ page: "journeys" })}>
                    See all journeys
                </a>
            </div>
        );
    }
    const resolved = resolveJourney(journey);
    return (
        <article className="max-w-4xl">
            <a href={hrefFor({ page: "journeys" })} className="mb-4 inline-flex items-center gap-1 text-300 font-semibold text-brand-foreground hover:underline">
                <ArrowRight size={14} aria-hidden className="rotate-180" /> Guided journeys
            </a>
            <h1 className="text-page-title text-emphasis-foreground">{journey.title}</h1>
            <p className="mt-1 max-w-3xl text-page-subtitle text-muted-foreground">{journey.tagline}</p>
            <p className="mb-6 mt-1 font-mono-ui text-[12px] text-muted-foreground">For: {journey.audience}</p>

            {journey.feature === "va" && <VaDisclaimer />}

            {resolved.unresolved.length > 0 && (
                <div role="alert" className="mb-4 rounded-xl border border-dashed border-bad-border bg-bad-bg p-3 text-300 text-bad-fg">
                    {resolved.unresolved.length} step{resolved.unresolved.length === 1 ? "" : "s"} point at demos that are not in this hub:{" "}
                    <span className="font-mono-ui">{resolved.unresolved.map((s) => s.demo).join(", ")}</span>
                </div>
            )}

            <ol className="relative space-y-3 border-l border-border pl-6">
                {resolved.steps.map(({ step, demo }, i) => (
                    <li key={step.id} className="relative">
                        <span
                            aria-hidden
                            className="absolute -left-[37px] top-4 grid h-6 w-6 place-items-center rounded-full border border-signal bg-background font-mono-ui text-[11px] font-semibold text-signal-foreground"
                        >
                            {i + 1}
                        </span>
                        <div className="rounded-xl border border-border bg-card p-4">
                            <h2 className="mb-1 text-400 font-semibold text-emphasis-foreground">{step.title}</h2>
                            <p className="mb-3 text-300 text-muted-foreground">{step.narrative}</p>
                            {demo ? (
                                <div className="flex flex-wrap items-center gap-3">
                                    <a
                                        href={hrefFor({ page: "demo", slug: demo.slug, from: `journey:${journey.id}` })}
                                        className="inline-flex items-center gap-1.5 rounded-lg border border-brand bg-brand px-3 py-1.5 text-300 font-semibold text-on-brand hover:brightness-110"
                                    >
                                        Open {demo.title} <ArrowRight size={14} aria-hidden />
                                    </a>
                                    <ReadinessBadge demo={demo} />
                                    {demoReadiness(demo).level !== "ready" && (
                                        <span className="text-[12px] text-muted-foreground">Check readiness before presenting.</span>
                                    )}
                                </div>
                            ) : (
                                <p className="inline-flex items-center gap-1 font-mono-ui text-[12px] text-bad-fg">
                                    <Link2Off size={12} aria-hidden /> link missing: {step.demo}
                                </p>
                            )}
                        </div>
                    </li>
                ))}
            </ol>

            {journey.docs && journey.docs.length > 0 && (
                <section className="mt-6 rounded-xl border border-border bg-surface-2 p-4">
                    <h2 className="mb-2 flex items-center gap-2 text-300 font-semibold text-emphasis-foreground">
                        <Workflow size={14} aria-hidden /> Beyond Fabric
                    </h2>
                    <ul className="space-y-1.5">
                        {journey.docs.map((d) => (
                            <li key={d.url}>
                                <a href={d.url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 text-300 font-semibold text-brand-foreground hover:underline">
                                    {d.label} <ArrowUpRight size={13} aria-hidden />
                                </a>
                            </li>
                        ))}
                    </ul>
                </section>
            )}
        </article>
    );
}
