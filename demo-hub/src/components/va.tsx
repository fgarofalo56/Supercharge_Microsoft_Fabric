import { useMemo } from "react";
import { ArrowRight, Info, Presentation, RefreshCw, Route as RouteIcon, Store } from "lucide-react";
import { KpiCard } from "@microsoft/fabric-visuals";
import { useThemeContext } from "@/hooks/theme.context";
import { useSemanticModelQuery } from "@/hooks/use-semantic-model-query";
import { hrefFor } from "@/lib/route";
import { VA_DISCLAIMER, getDemo, type Demo } from "@/data/demos";
import { journeys } from "@/data/journeys";
import { RUN_OF_SHOW_ID } from "@/data/scripts";
import { vaKpiModelDeployed, vaSections } from "@/data/va";
import { VA_KPI_SOURCE, vaKpisQuery } from "@/queries/va/kpis";
import { StatusBadge } from "./demo-ui";

/** Neutral, verbatim disclaimer banner shown on every VA page. */
export function VaDisclaimer() {
    return (
        <div role="note" data-testid="va-disclaimer" className="mb-5 flex gap-2 rounded-xl border border-warn-border bg-warn-bg p-3 text-300 text-warn-fg">
            <Info size={16} aria-hidden className="mt-0.5 shrink-0" />
            <span>{VA_DISCLAIMER}</span>
        </div>
    );
}

// ---------------- Live KPI strip ----------------

const VA_KPI_KEYS: { key: string; subtitle: string }[] = [
    { key: "[Pending Claims]", subtitle: "Latest month, synthetic" },
    { key: "[Backlog Claims]", subtitle: "Latest month, synthetic" },
    { key: "[Backlog %]", subtitle: "Backlog over pending" },
    { key: "[Claims Completed]", subtitle: "All months, synthetic" },
    { key: "[Avg Days to Complete]", subtitle: "Weighted by completions" },
];

function KpiFrame({ state, children }: { state: string; children: React.ReactNode }) {
    return (
        <section aria-label="Live VA claims metrics" data-testid="va-kpis" data-state={state} className="mb-6 rounded-2xl border border-border bg-card p-4 sm:p-5">
            <div className="mb-3 flex flex-wrap items-center gap-x-3 gap-y-1 font-mono-ui text-[12px] text-muted-foreground">
                <span className="inline-flex items-center gap-2">
                    <span
                        className={`inline-flex h-2 w-2 rounded-full ${state === "error" ? "bg-bad-fg" : state === "ready" ? "bg-ok-fg" : "bg-muted-foreground"}`}
                        aria-hidden
                    />
                    {state === "ready" ? "live" : state === "error" ? "unavailable" : state === "not-deployed" ? "not yet deployed" : "connecting"}
                </span>
                <span>
                    {VA_KPI_SOURCE.model} in {VA_KPI_SOURCE.workspace} via Rayfin connector, as you (Fabric SSO). Synthetic data.
                </span>
            </div>
            {children}
        </section>
    );
}

function VaKpisLive() {
    const { theme } = useThemeContext();
    const def = useMemo(() => vaKpisQuery(), []);
    const { data, isLoading, error, refetch } = useSemanticModelQuery(def);

    const value = (key: string): number | null => {
        if (data?.status !== "success") return null;
        const idx = data.table.columns.findIndex((c) => c.name === key);
        const v = idx >= 0 ? data.table.rows[0]?.[idx] : null;
        return typeof v === "number" ? v : null;
    };
    const failed = !!error || (!!data && data.status !== "success");
    const state = failed ? "error" : isLoading || !data ? "loading" : "ready";

    return (
        <KpiFrame state={state}>
            {state === "error" ? (
                <div role="alert" className="flex flex-wrap items-center gap-3 rounded-xl border border-bad-border bg-bad-bg p-4 text-300 text-bad-fg">
                    <span className="min-w-0 flex-1">
                        Live metrics are unavailable{error ? `: ${error.message}` : ". The query did not return a result."} Check your access to the model, then retry.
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
                    {VA_KPI_KEYS.map(({ key, subtitle }) => {
                        const meta = def.columnMetadata[key];
                        const v = state === "ready" ? value(key) : null;
                        if (state === "loading") return <div key={key} className="h-[104px] animate-pulse rounded-xl border border-border bg-surface-2" aria-busy="true" />;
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
                                header={{ title: meta.displayName ?? key, subtitle }}
                                theme={theme}
                                callout={{ metric: { value: v, format: meta.format, displayUnits: "none" } }}
                            />
                        );
                    })}
                </div>
            )}
        </KpiFrame>
    );
}

/**
 * Live KPIs from the synthetic disability-claims model. When the "va" connector is not
 * configured for this tenant the strip renders nothing and sends no query.
 */
export function VaKpis({ deployed = vaKpiModelDeployed() }: { deployed?: boolean }) {
    if (!deployed) return null;
    return <VaKpisLive />;
}

// ---------------- Domain map ----------------

/** Six VA domains, each pointing at its flagship demos, all under one Fabric domain. */
export function VaDomainMap() {
    return (
        <figure data-testid="va-domain-map" className="mb-6 rounded-2xl border border-border bg-card p-4 sm:p-5">
            <figcaption className="mb-3 text-400 font-semibold text-emphasis-foreground">Domain map: six domains, one governed OneLake</figcaption>
            <div className="mx-auto mb-3 max-w-sm rounded-2xl border-2 border-signal bg-surface-2 p-3 text-center">
                <div className="font-heading text-[18px] font-bold text-emphasis-foreground">VA Mission</div>
                <div className="font-mono-ui text-[12px] text-muted-foreground">Fabric domain, one workspace per subdomain</div>
            </div>
            <div aria-hidden className="mx-auto mb-3 h-4 w-px border-l border-dashed border-signal" />
            <ul className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-3" aria-label="VA domains and their flagships">
                {vaSections.map((s) => (
                    <li key={s.id} data-domain={s.id} className="rounded-xl border border-border bg-surface-2 p-3">
                        <a href={hrefFor({ page: "section", id: s.id })} className="text-300 font-semibold text-emphasis-foreground hover:underline">
                            {s.title}
                        </a>
                        <ul className="mt-2 space-y-1.5">
                            {s.demos
                                .map(getDemo)
                                .filter((d): d is Demo => !!d)
                                .map((d) => (
                                    <li key={d.slug} data-flagship={d.slug} className="flex items-center justify-between gap-2">
                                        <a href={hrefFor({ page: "demo", slug: d.slug, from: s.id })} className="min-w-0 truncate text-[13px] text-foreground hover:underline">
                                            {d.title}
                                        </a>
                                        <StatusBadge status={d.status} label={d.status === "planned" ? "Planned" : d.status === "start" ? "Live" : d.status === "setup" ? "Setup step" : "Validated"} />
                                    </li>
                                ))}
                        </ul>
                    </li>
                ))}
            </ul>
        </figure>
    );
}

// ---------------- Landing page ----------------

export function VaLandingPage() {
    const vaJourneys = journeys.filter((j) => j.feature === "va");
    return (
        <>
            <div className="mb-4">
                <h1 className="text-page-title text-emphasis-foreground">VA Mission</h1>
                <p className="mt-1 max-w-3xl text-page-subtitle text-muted-foreground">
                    Benefits, health access, health programs, memorial and enterprise use cases on Microsoft Fabric, built entirely on synthetic data.
                </p>
            </div>
            <VaDisclaimer />
            <div className="mb-5 flex flex-wrap gap-2">
                <a
                    href={hrefFor({ page: "present", id: RUN_OF_SHOW_ID })}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-brand bg-brand px-3 py-2 text-300 font-semibold text-on-brand hover:brightness-110"
                >
                    <Presentation size={15} aria-hidden /> Present the run of show
                </a>
                <a
                    href={hrefFor({ page: "marketplace" })}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-card px-3 py-2 text-300 font-semibold text-foreground hover:border-brand-foreground hover:bg-accent"
                >
                    <Store size={15} aria-hidden /> Data marketplace
                </a>
            </div>
            <VaKpis />
            <VaDomainMap />
            {vaJourneys.length > 0 && (
                <section className="mb-6" aria-labelledby="va-journeys">
                    <h2 id="va-journeys" className="mb-3 text-500 font-semibold text-emphasis-foreground">
                        Guided journeys
                    </h2>
                    <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                        {vaJourneys.map((j) => (
                            <a
                                key={j.id}
                                href={hrefFor({ page: "journey", id: j.id })}
                                className="group flex items-start gap-3 rounded-xl border border-border bg-card p-4 hover:border-brand-foreground/60"
                            >
                                <RouteIcon size={18} aria-hidden className="mt-0.5 shrink-0 text-signal-foreground" />
                                <span className="min-w-0 flex-1">
                                    <span className="block text-400 font-semibold text-emphasis-foreground group-hover:text-brand-foreground">{j.title}</span>
                                    <span className="block text-300 text-muted-foreground">{j.tagline}</span>
                                </span>
                                <ArrowRight size={14} aria-hidden className="mt-1 shrink-0 text-muted-foreground" />
                            </a>
                        ))}
                    </div>
                </section>
            )}
        </>
    );
}
