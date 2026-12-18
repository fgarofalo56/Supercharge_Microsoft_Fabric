import { useState } from "react";
import {
    AppWindow,
    ArrowRight,
    BarChart3,
    BellRing,
    FlaskConical,
    Map as MapIcon,
    BookOpen,
    Bot,
    Check,
    Copy,
    Database,
    ExternalLink,
    FolderOpen,
    Gauge,
    Layers,
    Link2Off,
    Network,
    NotebookPen,
    Presentation,
    Radio,
    Warehouse,
    Workflow,
    Wrench,
    type LucideIcon,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { hrefFor } from "@/lib/route";
import { getSetupGuide } from "@/data/setup-guides";
import { workspaceGovernance, type CatalogGovernance, type CatalogWorkspace } from "@/data/catalog";
import {
    STATUS_META,
    demoDeployed,
    demoDocUrl,
    demoReadiness,
    demoWorkloads,
    demoWorkspace,
    visibleButtons,
    type ButtonKind,
    type Demo,
    type DemoStatus,
    type ReadinessLevel,
    type ResolvedButton,
} from "@/data/demos";

const STATUS_CLASS: Record<DemoStatus, string> = {
    ready: "bg-ok-bg text-ok-fg border-ok-border",
    start: "bg-info-bg text-info-fg border-info-border",
    setup: "bg-warn-bg text-warn-fg border-warn-border",
    config: "bg-bad-bg text-bad-fg border-bad-border",
    tutorial: "bg-learn-bg text-learn-fg border-learn-border",
    planned: "bg-surface-2 text-muted-foreground border-dashed border-border",
};

export function StatusBadge({ status, label, className }: { status: DemoStatus; label?: string; className?: string }) {
    const meta = STATUS_META[status];
    return (
        <span
            title={meta.help}
            className={cn("inline-flex items-center whitespace-nowrap rounded-full border px-2 py-0.5 text-[12px] font-semibold", STATUS_CLASS[status], className)}
        >
            {label ?? meta.label}
        </span>
    );
}

const READINESS_CLASS: Record<ReadinessLevel, string> = {
    ready: "bg-ok-bg text-ok-fg border-ok-border",
    attention: "bg-warn-bg text-warn-fg border-warn-border",
    blocked: "bg-bad-bg text-bad-fg border-bad-border",
    guided: "bg-learn-bg text-learn-fg border-learn-border",
};

const READINESS_DOT: Record<ReadinessLevel, string> = {
    ready: "bg-ok-fg",
    attention: "bg-warn-fg",
    blocked: "bg-bad-fg",
    guided: "bg-learn-fg",
};

/** Readiness derived from the demo status, plus a count of unresolved links. */
export function ReadinessBadge({ demo, className }: { demo: Demo; className?: string }) {
    const r = demoReadiness(demo);
    return (
        <span className={cn("inline-flex flex-wrap items-center gap-1.5", className)} data-readiness={r.level}>
            <span
                title={`${demo.statusLabel ?? STATUS_META[demo.status].label}. ${r.help}`}
                className={cn("inline-flex items-center gap-1.5 whitespace-nowrap rounded-full border px-2 py-0.5 text-[12px] font-semibold", READINESS_CLASS[r.level])}
            >
                <span aria-hidden className={cn("h-1.5 w-1.5 rounded-full", READINESS_DOT[r.level])} />
                {r.label}
            </span>
            {r.missingLinks > 0 && (
                <span
                    title="Some links could not be matched to items in this tenant's catalog"
                    className="inline-flex items-center gap-1 whitespace-nowrap rounded-full border border-dashed border-bad-border bg-bad-bg px-2 py-0.5 font-mono-ui text-[11px] font-semibold text-bad-fg"
                >
                    <Link2Off size={11} aria-hidden /> {r.missingLinks} link{r.missingLinks === 1 ? "" : "s"} missing
                </span>
            )}
        </span>
    );
}

const KIND_ICON: Record<ButtonKind, LucideIcon> = {
    report: BarChart3,
    model: Layers,
    agent: Bot,
    ontology: Network,
    lakehouse: Database,
    warehouse: Warehouse,
    notebook: NotebookPen,
    kqlDashboard: Gauge,
    eventhouse: Radio,
    pipeline: Workflow,
    map: MapIcon,
    activator: BellRing,
    ml: FlaskConical,
    app: AppWindow,
    guide: BookOpen,
    workspace: FolderOpen,
};

export function LaunchButton({ button, compact }: { button: ResolvedButton; compact?: boolean }) {
    const Icon = KIND_ICON[button.kind];
    const size = compact ? "px-2.5 py-1 text-[12px]" : "px-3 py-2 text-300";
    if (button.missing || !button.url) {
        return (
            <span
                role="note"
                aria-disabled="true"
                title="This item is not in the tenant catalog, so there is nothing to open yet."
                className={cn("inline-flex cursor-not-allowed items-center gap-1.5 rounded-lg border border-dashed border-bad-border bg-bad-bg font-semibold text-bad-fg", size)}
            >
                <Icon size={compact ? 13 : 15} aria-hidden />
                {button.label}
                <span className="font-mono-ui text-[11px] font-medium">link missing</span>
            </span>
        );
    }
    return (
        <a
            href={button.url}
            target="_blank"
            rel="noopener noreferrer"
            className={cn(
                "inline-flex items-center gap-1.5 rounded-lg border font-semibold transition-colors",
                size,
                button.primary
                    ? "border-brand bg-brand text-on-brand hover:brightness-110"
                    : "border-border bg-card text-foreground hover:border-brand-foreground hover:bg-accent",
            )}
        >
            <Icon size={compact ? 13 : 15} aria-hidden />
            {button.label}
            <ExternalLink size={compact ? 11 : 12} aria-hidden className="opacity-60" />
        </a>
    );
}

export function CopyButton({ text, label = "Copy question" }: { text: string; label?: string }) {
    const [copied, setCopied] = useState(false);
    const [failed, setFailed] = useState(false);
    const copy = async () => {
        try {
            await navigator.clipboard.writeText(text);
            setCopied(true);
            setFailed(false);
            setTimeout(() => setCopied(false), 1500);
        } catch {
            setFailed(true);
        }
    };
    return (
        <button
            type="button"
            onClick={copy}
            aria-label={copied ? "Copied" : label}
            title={failed ? "Clipboard blocked by the browser; select the text instead" : "Copy"}
            className="inline-flex shrink-0 items-center gap-1 rounded-md border border-border px-2 py-1 text-[12px] font-semibold text-muted-foreground hover:bg-accent hover:text-foreground"
        >
            {copied ? <Check size={13} aria-hidden /> : <Copy size={13} aria-hidden />}
            {copied ? "Copied" : failed ? "Blocked" : "Copy"}
        </button>
    );
}

/** Opens the presenter view for a demo; every demo has a script (authored or derived). */
export function PresentButton({ slug, compact }: { slug: string; compact?: boolean }) {
    return (
        <a
            href={hrefFor({ page: "present", id: slug })}
            className={cn(
                "inline-flex items-center gap-1.5 rounded-lg border border-signal bg-surface-2 font-semibold text-emphasis-foreground hover:bg-accent",
                compact ? "px-2.5 py-1 text-[12px]" : "px-3 py-2 text-300",
            )}
        >
            <Presentation size={compact ? 13 : 15} aria-hidden /> Present
        </a>
    );
}

/** Opens a demo's operator setup guide; renders nothing when the demo has none. */
export function SetupGuideButton({ slug, compact }: { slug: string; compact?: boolean }) {
    if (!getSetupGuide(slug)) return null;
    return (
        <a
            href={hrefFor({ page: "setup", slug })}
            className={cn(
                "inline-flex items-center gap-1.5 rounded-lg border border-warn-border bg-warn-bg font-semibold text-warn-fg hover:brightness-95",
                compact ? "px-2.5 py-1 text-[12px]" : "px-3 py-2 text-300",
            )}
        >
            <Wrench size={compact ? 13 : 15} aria-hidden /> Setup guide
        </a>
    );
}

/** Marks a demo whose core runs outside Fabric. */
export function AzureBadge({ className }: { className?: string }) {
    return (
        <span
            data-testid="azure-badge"
            title="The core of this demo runs in Azure services outside Fabric (for example Foundry, Azure AI Search or Document Intelligence)."
            className={cn(
                "inline-flex items-center whitespace-nowrap rounded-full border border-dashed border-border bg-surface-2 px-2 py-0.5 text-[12px] font-semibold text-muted-foreground",
                className,
            )}
        >
            Optional — needs Azure resources
        </span>
    );
}

/**
 * Tags, sensitivity label and sharing state read back from the tenant. Renders nothing when the
 * catalog has no governance data for the demo, so an ungoverned demo never shows a guess.
 */
export function GovernanceChips({ governance, className }: { governance: CatalogGovernance | null | undefined; className?: string }) {
    const g = workspaceGovernance(governance ? ({ governance } as CatalogWorkspace) : undefined);
    if (!g) return null;
    return (
        <div data-testid="governance-chips" className={cn("flex flex-wrap items-center gap-1", className)}>
            {/* Sharing text only when it is known: a label was read back. Unknown shows nothing. */}
            {g.shareable !== null && (
                <span
                    title={g.shareable ? "The manifest allows public sharing and the sensitivity label read back from the tenant matches." : "Not confirmed as safe for public sharing."}
                    className={cn(
                        "inline-flex items-center whitespace-nowrap rounded-full border px-2 py-0.5 text-[12px] font-semibold",
                        g.shareable ? "border-ok-border bg-ok-bg text-ok-fg" : "border-border bg-surface-2 text-muted-foreground",
                    )}
                >
                    {g.shareable ? "Shareable publicly" : "Internal only"}
                </span>
            )}
            {g.label && (
                <span className="inline-flex items-center whitespace-nowrap rounded border border-border bg-surface-2 px-1.5 py-0.5 font-mono-ui text-[11px] text-muted-foreground">
                    Label: {g.label}
                </span>
            )}
            {g.tags.map((t) => (
                <span key={t} className="rounded border border-border bg-surface-2 px-1.5 py-0.5 font-mono-ui text-[11px] text-muted-foreground">
                    Tag: {t}
                </span>
            ))}
        </div>
    );
}

/** Shown instead of launch buttons when the demo's workspace is not in this tenant's catalog. */
export function NotDeployed({ demo, compact }: { demo: Demo; compact?: boolean }) {
    return (
        <span data-testid="not-deployed" className={cn("inline-flex flex-wrap items-center gap-2 text-muted-foreground", compact ? "text-[12px]" : "text-300")}>
            <span className="font-semibold">Not deployed in this tenant</span>
            <a href={demoDocUrl(demo)} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 font-semibold text-brand-foreground hover:underline">
                Docs <ExternalLink size={compact ? 11 : 12} aria-hidden />
            </a>
        </span>
    );
}

export function DemoCard({ demo, from }: { demo: Demo; from?: string }) {
    const deployed = demoDeployed(demo);
    const buttons = visibleButtons(demo).filter((b) => b.primary).slice(0, 2);
    const workloads = demoWorkloads(demo).slice(0, 3);
    const href = hrefFor({ page: "demo", slug: demo.slug, from });
    return (
        <article className="group flex flex-col rounded-xl border border-border bg-card p-4 transition-colors hover:border-brand-foreground/60">
            <div className="mb-2 flex flex-wrap items-center gap-1.5">
                <ReadinessBadge demo={demo} />
                {demo.requires === "azure" && <AzureBadge />}
            </div>
            <a href={href} className="mb-1.5 text-400 font-semibold leading-snug text-emphasis-foreground hover:text-brand-foreground hover:underline">
                {demo.title}
            </a>
            <p className="mb-3 flex-1 text-300 text-muted-foreground">{demo.pitch}</p>
            <div className="mb-3 flex flex-wrap gap-1">
                {workloads.map((w) => (
                    <span key={w} className="rounded border border-border bg-surface-2 px-1.5 py-0.5 font-mono-ui text-[11px] text-muted-foreground">
                        {w}
                    </span>
                ))}
            </div>
            <GovernanceChips governance={deployed ? demoWorkspace(demo)?.governance : undefined} className="mb-3" />
            <div className="flex flex-wrap items-center gap-2">
                {deployed ? buttons.map((b) => <LaunchButton key={`${b.label}-${b.url}`} button={b} compact />) : <NotDeployed demo={demo} compact />}
                <PresentButton slug={demo.slug} compact />
                <SetupGuideButton slug={demo.slug} compact />
                <a href={href} className="ml-auto inline-flex items-center gap-1 text-[12px] font-semibold text-brand-foreground hover:underline">
                    Details <ArrowRight size={12} aria-hidden />
                </a>
            </div>
        </article>
    );
}
