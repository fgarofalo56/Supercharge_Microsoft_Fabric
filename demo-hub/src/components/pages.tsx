import { useMemo } from "react";
import { ArrowLeft, ArrowRight, ExternalLink, Info, Lightbulb, MessageSquareText, RefreshCw, Sprout } from "lucide-react";
import { KpiCard } from "@microsoft/fabric-visuals";
import { useThemeContext } from "@/hooks/theme.context";
import { useSemanticModelQuery } from "@/hooks/use-semantic-model-query";
import { hrefFor } from "@/lib/route";
import { connectorConfigured } from "@/lib/connector-config";
import { workspaces, totalItems } from "@/data/catalog";
import {
    STATUS_META,
    demoDeployed,
    demoDescription,
    demoReadiness,
    demoWorkloads,
    demoWorkspace,
    demos,
    getDemo,
    homeQuickLaunch,
    resolveButtons,
    visibleButtons,
    resources,
    sections,
    type Demo,
    type DemoStatus,
} from "@/data/demos";
import { getJourney, journeys } from "@/data/journeys";
import { homeKpisQuery } from "@/queries/home/kpis";
import { ArchitectureHero } from "./architecture-hero";
import { AzureBadge, CopyButton, DemoCard, LaunchButton, NotDeployed, PresentButton, ReadinessBadge, SetupGuideButton, StatusBadge } from "./demo-ui";
import { getSetupGuide } from "@/data/setup-guides";
import { VaDisclaimer, VaKpis } from "./va";
import { CapabilityMap, JourneyCard } from "./showcase";

function PageHeader({ title, subtitle }: { title: string; subtitle?: string }) {
    return (
        <div className="mb-6">
            <h1 className="text-page-title text-emphasis-foreground">{title}</h1>
            {subtitle && <p className="mt-1 max-w-3xl text-page-subtitle text-muted-foreground">{subtitle}</p>}
        </div>
    );
}

function DemoGrid({ list, from }: { list: Demo[]; from?: string }) {
    return (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 2xl:grid-cols-3">
            {list.map((d) => (
                <DemoCard key={d.slug} demo={d} from={from} />
            ))}
        </div>
    );
}

// ---------------- Home ----------------

const KPI_KEYS: { key: string; compact: boolean }[] = [
    { key: "[Row Count]", compact: false },
    { key: "[Total Drug Cost]", compact: true },
    { key: "[Total Claims]", compact: true },
    { key: "[Cost per Claim]", compact: false },
    { key: "[Total Beneficiaries]", compact: true },
];

/** Live CMS KPI strip; renders nothing when the "cms" connector is not configured for this tenant. */
export function LiveKpis({ configured = connectorConfigured("cms") }: { configured?: boolean }) {
    if (!configured) return null;
    return <LiveKpisInner />;
}

function LiveKpisInner() {
    const { theme } = useThemeContext();
    const def = useMemo(() => homeKpisQuery(), []);
    const { data, isLoading, error, refetch } = useSemanticModelQuery(def);

    const value = (key: string): number | null => {
        if (data?.status !== "success") return null;
        const idx = data.table.columns.findIndex((c) => c.name === key);
        const v = idx >= 0 ? data.table.rows[0]?.[idx] : null;
        return typeof v === "number" ? v : null;
    };
    const failed = !!error || (!!data && data.status !== "success");
    const state = failed ? "error" : isLoading || !data ? "loading" : "ready";
    // The model is deployed before cms_pipeline has built its tables, so the query names a table that isn't there yet.
    const dataPending = /invalid object name/i.test(error?.message ?? "");

    return (
        <section aria-label="Live CMS Part D metrics" data-state={state} className="mb-8 rounded-2xl border border-border bg-card p-4 sm:p-5">
            <div className="mb-3 flex flex-wrap items-center gap-x-3 gap-y-1 font-mono-ui text-[12px] text-muted-foreground">
                <span className="inline-flex items-center gap-2">
                    <span className="relative flex h-2 w-2" aria-hidden>
                        {state === "ready" && <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-ok-fg opacity-60" />}
                        <span className={`relative inline-flex h-2 w-2 rounded-full ${state === "error" ? "bg-bad-fg" : state === "ready" ? "bg-ok-fg" : "bg-muted-foreground"}`} />
                    </span>
                    {state === "ready" ? "live" : dataPending ? "data loading" : state === "error" ? "unavailable" : "connecting"}
                </span>
                <span>
                    cms_semantic_model via Rayfin connector, as you (Fabric SSO)
                </span>
            </div>
            {state === "error" ? (
                <div role="alert" className="flex flex-wrap items-center gap-3 rounded-xl border border-bad-border bg-bad-bg p-4 text-300 text-bad-fg">
                    <span className="min-w-0 flex-1">
                        {dataPending
                            ? "CMS data is still loading. The cms_pipeline run takes about 30 minutes after a deploy, then this strip fills in. If it stays empty, check that run in the CMS workspace."
                            : `Live metrics are unavailable${error ? `: ${error.message}` : ". The query did not return a result."} Check your access to the model, then retry.`}
                    </span>
                    <button
                        type="button"
                        onClick={() => void refetch()}
                        className="inline-flex items-center gap-1.5 rounded-lg border border-bad-border px-3 py-1.5 text-[13px] font-semibold hover:bg-card"
                    >
                        <RefreshCw size={13} aria-hidden /> Retry
                    </button>
                </div>
            ) : (
                <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-5">
                    {KPI_KEYS.map(({ key, compact }) => {
                        const meta = def.columnMetadata[key];
                        const v = state === "ready" ? value(key) : null;
                        if (state === "loading") {
                            return <div key={key} className="h-[104px] animate-pulse rounded-xl border border-border bg-surface-2" aria-busy="true" />;
                        }
                        if (v === null) {
                            return (
                                <div key={key} className="flex h-[104px] flex-col justify-center rounded-xl border border-dashed border-border bg-surface-2 px-4">
                                    <div className="text-300 font-semibold text-foreground">{meta.displayName ?? key}</div>
                                    <div className="font-mono-ui text-[12px] text-muted-foreground">No value returned</div>
                                </div>
                            );
                        }
                        return (
                            <KpiCard
                                key={key}
                                header={{ title: meta.displayName ?? key, subtitle: "CMS Part D, 2013–2024" }}
                                theme={theme}
                                callout={{ metric: { value: v, format: meta.format, displayUnits: compact ? "compact" : "none" } }}
                            />
                        );
                    })}
                </div>
            )}
        </section>
    );
}

export function HomePage() {
    const quick = homeQuickLaunch.map(getDemo).filter((d): d is Demo => !!d);
    const counts = demos.reduce<Record<DemoStatus, number>>(
        (acc, d) => ({ ...acc, [d.status]: acc[d.status] + 1 }),
        { ready: 0, start: 0, setup: 0, config: 0, tutorial: 0, planned: 0 },
    );
    return (
        <>
            <section className="bg-blueprint mb-8 overflow-hidden rounded-2xl border border-border p-5 sm:p-8">
                <div className="max-w-3xl">
                    <h1 className="mb-2 font-mono-ui text-[13px] font-semibold text-signal-foreground">Fabric Demo Hub</h1>
                    <p className="mb-3 text-[30px] font-bold leading-[1.1] tracking-tight text-emphasis-foreground sm:text-[44px]">
                        Fabric at the core. Everything else plugs in.
                    </p>
                    <p className="text-[15px] leading-relaxed text-muted-foreground sm:text-[16px]">
                        Data from AWS, Google Cloud, Snowflake, Databricks and Microsoft sources lands in one OneLake, is served by every Fabric engine, and
                        reaches people through agents, Copilot and apps. {demos.length} demos across {workspaces.length} workspaces and {totalItems} Fabric
                        items show each step running in this tenant.
                    </p>
                    <div className="mt-5 flex flex-wrap gap-2">
                        <a href={hrefFor({ page: "capabilities" })} className="inline-flex items-center gap-1.5 rounded-lg border border-brand bg-brand px-4 py-2 text-300 font-semibold text-on-brand hover:brightness-110">
                            Explore the capability map <ArrowRight size={14} aria-hidden />
                        </a>
                        <a href={hrefFor({ page: "journeys" })} className="rounded-lg border border-border bg-card px-4 py-2 text-300 font-semibold text-foreground hover:bg-accent">
                            Follow a guided journey
                        </a>
                        <a href={hrefFor({ page: "section", id: "healthcare" })} className="rounded-lg border border-border bg-card px-4 py-2 text-300 font-semibold text-foreground hover:bg-accent">
                            Healthcare showcase
                        </a>
                    </div>
                </div>
                <div className="mt-6 rounded-xl border border-border bg-card/80 p-3 backdrop-blur-sm sm:p-4">
                    <ArchitectureHero />
                </div>
            </section>

            <LiveKpis />

            <section className="mb-10" aria-labelledby="home-journeys">
                <div className="mb-3 flex flex-wrap items-baseline justify-between gap-2">
                    <h2 id="home-journeys" className="text-500 font-semibold text-emphasis-foreground">
                        Guided journeys
                    </h2>
                    <a href={hrefFor({ page: "journeys" })} className="inline-flex items-center gap-1 text-300 font-semibold text-brand-foreground hover:underline">
                        All journeys <ArrowRight size={13} aria-hidden />
                    </a>
                </div>
                <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
                    {journeys.map((j) => (
                        <JourneyCard key={j.id} journey={j} />
                    ))}
                </div>
            </section>

            <section className="mb-10" aria-labelledby="home-capabilities">
                <div className="mb-4 flex flex-wrap items-baseline justify-between gap-2">
                    <h2 id="home-capabilities" className="text-500 font-semibold text-emphasis-foreground">
                        Capability map
                    </h2>
                    <a href={hrefFor({ page: "capabilities" })} className="inline-flex items-center gap-1 text-300 font-semibold text-brand-foreground hover:underline">
                        Open full page <ArrowRight size={13} aria-hidden />
                    </a>
                </div>
                <CapabilityMap />
            </section>

            <section className="mb-8 grid grid-cols-1 gap-4 lg:grid-cols-3">
                <div className="rounded-xl border border-border bg-card p-5 lg:col-span-2">
                    <h2 className="mb-3 text-500 font-semibold text-emphasis-foreground">What this tenant shows</h2>
                    <ol className="space-y-3 text-300 text-foreground">
                        <li><span className="font-semibold">1. One copy of the data, every engine.</span> CMS Part D lands once in OneLake; Spark, the Warehouse, Direct Lake and KQL all read it without copies.</li>
                        <li><span className="font-semibold">2. Real scale, real data.</span> 304M public Medicare rows and 400 GB of FDA JSON, not a toy dataset.</li>
                        <li><span className="font-semibold">3. AI on governed data.</span> Data Agents, Copilot and an ontology answer business questions on top of the same semantic layer.</li>
                        <li><span className="font-semibold">4. Real time.</span> Streams into Eventhouse with live KQL dashboards and Activator alerts.</li>
                        <li><span className="font-semibold">5. Apps and operations.</span> Custom Fabric Apps (like this hub) plus platform monitoring and FinOps for the tenant itself.</li>
                    </ol>
                </div>
                <div className="flex flex-col gap-3">
                    <div className="rounded-xl border border-warn-border bg-warn-bg p-4 text-300 text-warn-fg">
                        <div className="mb-1 flex items-center gap-2 font-semibold"><Lightbulb size={16} aria-hidden /> Demo tip</div>
                        CMS reports are fastest on F64. On F16 the 304M-row fact table falls back to DirectQuery, so scale up before a big demo.
                    </div>
                    <div className="rounded-xl border border-border bg-card p-4 text-300">
                        <div className="mb-2 font-semibold text-emphasis-foreground">Demo readiness</div>
                        <ul className="space-y-1.5">
                            {(Object.keys(counts) as DemoStatus[]).map((s) => (
                                <li key={s} className="flex items-center justify-between gap-2">
                                    <a href={hrefFor({ page: "search", q: STATUS_META[s].label })} className="hover:underline"><StatusBadge status={s} /></a>
                                    <span className="font-mono-ui font-semibold tabular-nums text-foreground">{counts[s]}</span>
                                </li>
                            ))}
                        </ul>
                    </div>
                </div>
            </section>

            <section>
                <h2 className="mb-3 text-500 font-semibold text-emphasis-foreground">Quick launch</h2>
                <DemoGrid list={quick} from="home" />
            </section>
        </>
    );
}

// ---------------- Section ----------------

export function SectionPage({ id }: { id: string }) {
    const section = sections.find((s) => s.id === id);
    if (!section) return <NotFound />;
    const list = section.demos.map(getDemo).filter((d): d is Demo => !!d);
    return (
        <>
            <PageHeader title={section.title} subtitle={section.blurb} />
            {list.length === 0 ? (
                <div data-testid="section-empty" className="bg-blueprint rounded-2xl border border-dashed border-border p-6 sm:p-10">
                    <span className="mb-3 grid h-10 w-10 place-items-center rounded-lg border border-border bg-card text-signal-foreground">
                        <Sprout size={20} aria-hidden />
                    </span>
                    <h2 className="mb-1 text-500 font-semibold text-emphasis-foreground">No demos in this track yet</h2>
                    <p className="mb-4 max-w-2xl text-300 text-muted-foreground">
                        {section.intro ?? "Demos are added here as they are validated in this tenant."}
                    </p>
                    <div className="flex flex-wrap gap-2">
                        <a href={hrefFor({ page: "capabilities" })} className="inline-flex items-center gap-1.5 rounded-lg border border-brand bg-brand px-3 py-2 text-300 font-semibold text-on-brand hover:brightness-110">
                            Open the capability map <ArrowRight size={14} aria-hidden />
                        </a>
                        <a href={hrefFor({ page: "journeys" })} className="rounded-lg border border-border bg-card px-3 py-2 text-300 font-semibold text-foreground hover:bg-accent">
                            Browse guided journeys
                        </a>
                    </div>
                </div>
            ) : (
                <>
                    {section.disclaimer && <VaDisclaimer />}
                    <DemoGrid list={list} from={section.id} />
                    {section.planned && section.planned.length > 0 && (
                        <section data-testid="section-planned" aria-labelledby={`${section.id}-planned`} className="mt-6 rounded-xl border border-dashed border-border bg-surface-2 p-4">
                            <h2 id={`${section.id}-planned`} className="mb-2 flex flex-wrap items-center gap-2 text-400 font-semibold text-emphasis-foreground">
                                Also in the repo <StatusBadge status="planned" label="Planned" />
                            </h2>
                            <p className="mb-2 text-[13px] text-muted-foreground">Built and documented with synthetic data, not yet deployed or validated in this tenant.</p>
                            <ul className="flex flex-wrap gap-1.5">
                                {section.planned.map((p) => (
                                    <li key={p} className="rounded border border-border bg-card px-2 py-0.5 text-[13px] text-foreground">
                                        {p}
                                    </li>
                                ))}
                            </ul>
                        </section>
                    )}
                </>
            )}
        </>
    );
}

// ---------------- Demo detail ----------------

export function DemoPage({ slug, from }: { slug: string; from?: string }) {
    const demo = getDemo(slug);
    if (!demo) return <NotFound />;
    const ws = demoWorkspace(demo);
    const deployed = demoDeployed(demo);
    const buttons = visibleButtons(demo);
    const missing = deployed ? resolveButtons(demo).filter((b) => b.missing && !b.optional).length : 0;
    const readiness = demoReadiness(demo);
    const journeyId = from?.startsWith("journey:") ? from.slice("journey:".length) : undefined;
    const journey = journeyId ? getJourney(journeyId) : undefined;
    const back = from && from !== "home" && !journeyId ? sections.find((s) => s.id === from) : undefined;
    const backHref = journey
        ? hrefFor({ page: "journey", id: journey.id })
        : from === "capabilities"
          ? hrefFor({ page: "capabilities" })
          : back
            ? hrefFor({ page: "section", id: back.id })
            : hrefFor({ page: "home" });
    const backLabel = journey ? journey.title : from === "capabilities" ? "Capability map" : back ? back.title : "Home";
    const js = ws?.jumpstart;
    const chip = "rounded border border-border bg-surface-2 px-2 py-0.5 font-mono-ui text-muted-foreground";

    return (
        <article className="max-w-5xl">
            <a href={backHref} className="mb-4 inline-flex items-center gap-1 text-300 font-semibold text-brand-foreground hover:underline">
                <ArrowLeft size={14} aria-hidden /> {backLabel}
            </a>
            <div className="mb-2 flex flex-wrap items-center gap-3">
                <h1 className="text-page-title text-emphasis-foreground">{demo.title}</h1>
                <ReadinessBadge demo={demo} />
                {demo.requires === "azure" && <AzureBadge />}
            </div>
            <p className="mb-2 text-[16px] font-semibold text-foreground">{demo.pitch}</p>
            <p className="mb-4 max-w-3xl text-300 text-muted-foreground">{demoDescription(demo)}</p>
            {demo.stats && <p className="mb-4 max-w-3xl font-mono-ui text-[13px] font-semibold text-signal-foreground">{demo.stats}</p>}

            <div className="mb-5 flex flex-wrap gap-1.5 text-[12px]">
                {ws && <span className={chip}>Workspace: {ws.name}</span>}
                {js?.type && <span className={chip}>{js.type}</span>}
                {js?.difficulty && <span className={chip}>{js.difficulty}</span>}
                {js?.minutes_to_complete && <span className={chip}>~{js.minutes_to_complete} min</span>}
                {demoWorkloads(demo).map((w) => (
                    <a key={w} href={hrefFor({ page: "search", q: w })} className={`${chip} hover:text-foreground`}>
                        {w}
                    </a>
                ))}
            </div>

            <div className="mb-6 flex flex-wrap gap-2">
                <PresentButton slug={demo.slug} />
                <SetupGuideButton slug={demo.slug} />
                {deployed ? buttons.map((b) => <LaunchButton key={`${b.label}-${b.url}`} button={b} />) : <NotDeployed demo={demo} />}
            </div>
            {missing > 0 && (
                <p role="status" className="-mt-3 mb-6 text-[13px] text-bad-fg">
                    {missing} link{missing === 1 ? " is" : "s are"} missing from the tenant catalog and cannot be opened.
                </p>
            )}

            {sections.some((s) => s.disclaimer && s.demos.includes(demo.slug)) && <VaDisclaimer />}
            {demo.liveKpis === "va" && <VaKpis />}

            <div className={`mb-6 flex gap-2 rounded-xl border p-4 text-300 ${readiness.level === "ready" ? "border-ok-border bg-ok-bg text-ok-fg" : "border-border bg-surface-2"}`}>
                <Info size={16} aria-hidden className="mt-0.5 shrink-0" />
                <div>
                    <div className="font-semibold">{demo.statusLabel ?? STATUS_META[demo.status].label}</div>
                    <div className={readiness.level === "ready" ? "" : "text-foreground"}>{demo.statusNote}</div>
                    {getSetupGuide(demo.slug) && (
                        <a href={hrefFor({ page: "setup", slug: demo.slug })} className="mt-1 inline-flex items-center gap-1 font-semibold text-brand-foreground hover:underline">
                            Open the step-by-step setup guide <ArrowRight size={13} aria-hidden />
                        </a>
                    )}
                    {demo.tip && (
                        <div className={`mt-1 ${readiness.level === "ready" ? "" : "text-foreground"}`}>
                            <span className="font-semibold">Tip:</span> {demo.tip}
                        </div>
                    )}
                </div>
            </div>

            <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
                <section className="rounded-xl border border-border bg-card p-5">
                    <h2 className="mb-3 flex items-center gap-2 text-400 font-semibold text-emphasis-foreground">
                        <Lightbulb size={16} aria-hidden /> What to show
                    </h2>
                    <ul className="list-disc space-y-2 pl-5 text-300 text-foreground">
                        {demo.talkingPoints.map((t) => (
                            <li key={t}>{t}</li>
                        ))}
                    </ul>
                </section>
                {demo.questions && demo.questions.length > 0 && (
                    <section className="rounded-xl border border-border bg-card p-5">
                        <h2 className="mb-3 flex items-center gap-2 text-400 font-semibold text-emphasis-foreground">
                            <MessageSquareText size={16} aria-hidden /> Sample questions
                        </h2>
                        <ul className="space-y-2">
                            {demo.questions.map((q) => (
                                <li key={q.text} className="flex items-start gap-2 rounded-lg border border-border bg-surface-2 p-3">
                                    <div className="min-w-0 flex-1">
                                        <div className="font-mono-ui text-[11px] font-semibold text-muted-foreground">{q.target}</div>
                                        <div className="text-300 text-foreground">“{q.text}”</div>
                                        {q.answer && (
                                            <div className="mt-1 text-[12px] text-muted-foreground">
                                                <span className="font-semibold text-ok-fg">Verified answer:</span> {q.answer}
                                            </div>
                                        )}
                                    </div>
                                    <CopyButton text={q.text} />
                                </li>
                            ))}
                        </ul>
                    </section>
                )}
            </div>
        </article>
    );
}

// ---------------- Resources ----------------

export function ResourcesPage() {
    return (
        <>
            <PageHeader title="Resources" subtitle="External guides, catalogs and source repositories behind these demos." />
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
                {resources.map((r) => (
                    <a
                        key={r.url}
                        href={r.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="group rounded-xl border border-border bg-card p-5 transition-colors hover:border-brand-foreground/60"
                    >
                        <div className="mb-1 flex items-center justify-between gap-2 text-400 font-semibold text-emphasis-foreground group-hover:text-brand-foreground">
                            {r.title} <ExternalLink size={14} aria-hidden />
                        </div>
                        <p className="mb-2 text-300 text-muted-foreground">{r.text}</p>
                        <p className="truncate font-mono-ui text-[12px] text-muted-foreground">{r.url}</p>
                    </a>
                ))}
            </div>
        </>
    );
}

// ---------------- Search ----------------

export function filterDemos(q: string): Demo[] {
    const terms = q.toLowerCase().split(/\s+/).filter(Boolean);
    if (terms.length === 0) return demos;
    return demos.filter((d) => {
        const ws = demoWorkspace(d);
        const hay = [
            d.title,
            d.pitch,
            d.workspace,
            STATUS_META[d.status].label,
            d.statusLabel ?? "",
            ...demoWorkloads(d),
            ...(ws?.jumpstart?.scenarios ?? []),
            ...(ws?.items.map((i) => i.name) ?? []),
        ]
            .join(" ")
            .toLowerCase();
        return terms.every((t) => hay.includes(t));
    });
}

export function SearchPage({ q }: { q: string }) {
    const list = filterDemos(q);
    return (
        <>
            <PageHeader
                title={q ? `Results for “${q}”` : "All demos"}
                subtitle={`${list.length} of ${demos.length} demos. Search matches names, workloads, status and item names.`}
            />
            {list.length === 0 ? (
                <p className="text-300 text-muted-foreground">No demos match. Try “agent”, “streaming”, “ready” or “healthcare”.</p>
            ) : (
                <DemoGrid list={list} />
            )}
        </>
    );
}

export function NotFound() {
    return (
        <div className="py-20 text-center text-300 text-muted-foreground">
            Page not found. <a className="text-brand-foreground underline" href={hrefFor({ page: "home" })}>Go home</a>
        </div>
    );
}
