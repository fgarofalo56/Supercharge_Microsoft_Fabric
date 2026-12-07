import { useEffect, useRef, useState } from "react";
import { motion } from "framer-motion";
import { usePrefersReducedMotion } from "@/hooks/use-reduced-motion";

type Stage = "source" | "lake" | "engine" | "ai";

interface NodeSpec {
    id: string;
    label: string;
    sub: string;
}

const SOURCES: NodeSpec[] = [
    { id: "s3", label: "Amazon S3", sub: "shortcut" },
    { id: "adls", label: "Azure Data Lake", sub: "shortcut" },
    { id: "gcs", label: "Google Cloud Storage", sub: "shortcut" },
    { id: "spo", label: "SharePoint", sub: "shortcut" },
    { id: "snow", label: "Snowflake", sub: "mirroring" },
    { id: "dbx", label: "Databricks", sub: "mirroring" },
    { id: "sql", label: "SQL and Dataverse", sub: "mirroring" },
];

const ENGINES: NodeSpec[] = [
    { id: "de", label: "Data Engineering", sub: "Spark" },
    { id: "dw", label: "Warehouse", sub: "T-SQL" },
    { id: "rti", label: "Real-Time Intelligence", sub: "KQL" },
    { id: "ds", label: "Data Science", sub: "MLflow" },
    { id: "pbi", label: "Power BI", sub: "Direct Lake" },
];

const AI: NodeSpec[] = [
    { id: "agents", label: "Data agents", sub: "grounded Q and A" },
    { id: "copilot", label: "Copilot", sub: "in Fabric" },
    { id: "m365", label: "Copilot Studio and Teams", sub: "agents" },
    { id: "foundry", label: "Azure AI Foundry", sub: "agent tools" },
    { id: "apps", label: "Fabric Apps", sub: "Rayfin SDK" },
];

interface PlacedNode extends NodeSpec {
    stage: Stage;
    x: number;
    y: number;
    w: number;
    h: number;
    /** Optional explicit line breaks for the subtitle in the wide layout, where the node is narrow. */
    subLines?: string[];
}

interface Edge {
    id: string;
    d: string;
    pts: [number, number][];
    /** Primary edges carry a particle; secondary edges are faint context lines. */
    primary: boolean;
}

interface Layout {
    w: number;
    h: number;
    nodes: PlacedNode[];
    edges: Edge[];
    headers: { text: string; x: number; y: number; anchor: "start" | "middle" }[];
}

function bezier(x1: number, y1: number, x2: number, y2: number): Pick<Edge, "d" | "pts"> {
    const xm = (x1 + x2) / 2;
    const pts: [number, number][] = [];
    const n = 16;
    for (let i = 0; i <= n; i++) {
        const t = i / n;
        const u = 1 - t;
        pts.push([
            u * u * u * x1 + 3 * u * u * t * xm + 3 * u * t * t * xm + t * t * t * x2,
            u * u * u * y1 + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t * t * t * y2,
        ]);
    }
    return { d: `M ${x1} ${y1} C ${xm} ${y1}, ${xm} ${y2}, ${x2} ${y2}`, pts };
}

function line(x1: number, y1: number, x2: number, y2: number): Pick<Edge, "d" | "pts"> {
    const pts: [number, number][] = [];
    const n = 8;
    for (let i = 0; i <= n; i++) pts.push([x1 + ((x2 - x1) * i) / n, y1 + ((y2 - y1) * i) / n]);
    return { d: `M ${x1} ${y1} L ${x2} ${y2}`, pts };
}

function column(specs: NodeSpec[], stage: Stage, x: number, w: number, h: number, gap: number, cy: number): PlacedNode[] {
    const total = specs.length * h + (specs.length - 1) * gap;
    const top = cy - total / 2;
    return specs.map((s, i) => ({ ...s, stage, x, w, h, y: top + i * (h + gap) }));
}

function wideLayout(): Layout {
    const W = 1000;
    const H = 420;
    const cy = 226;
    const sources = column(SOURCES, "source", 6, 176, 38, 10, cy);
    const engines = column(ENGINES, "engine", 520, 176, 38, 26, cy);
    const ai = column(AI, "ai", 818, 176, 38, 26, cy);
    const hub: PlacedNode = {
        id: "onelake",
        label: "OneLake",
        sub: "one copy, Delta format",
        subLines: ["one copy", "Delta format"],
        stage: "lake",
        x: 300,
        y: cy - 75,
        w: 136,
        h: 150,
    };
    const edges: Edge[] = [];
    for (const s of sources) edges.push({ id: `${s.id}-lake`, ...bezier(s.x + s.w, s.y + s.h / 2, hub.x, cy), primary: true });
    for (const e of engines) edges.push({ id: `lake-${e.id}`, ...bezier(hub.x + hub.w, cy, e.x, e.y + e.h / 2), primary: true });
    engines.forEach((e, i) => {
        ai.forEach((a, j) => {
            edges.push({ id: `${e.id}-${a.id}`, ...bezier(e.x + e.w, e.y + e.h / 2, a.x, a.y + a.h / 2), primary: i === j });
        });
    });
    return {
        w: W,
        h: H,
        nodes: [...sources, hub, ...engines, ...ai],
        edges,
        headers: [
            { text: "Your data, where it lives", x: 6, y: 22, anchor: "start" },
            { text: "Unified storage", x: 368, y: 22, anchor: "middle" },
            { text: "Engines", x: 520, y: 22, anchor: "start" },
            { text: "AI and apps", x: 818, y: 22, anchor: "start" },
        ],
    };
}

function narrowLayout(): Layout {
    const W = 360;
    const nw = 168;
    const nh = 36;
    const gap = 8;
    const nodes: PlacedNode[] = [];
    const headers: Layout["headers"] = [];
    const edges: Edge[] = [];
    let y = 4;

    const band = (title: string, specs: NodeSpec[], stage: Stage) => {
        headers.push({ text: title, x: 8, y: y + 12, anchor: "start" });
        y += 22;
        const start = y;
        specs.forEach((s, i) => {
            const col = i % 2;
            const row = Math.floor(i / 2);
            nodes.push({ ...s, stage, x: 8 + col * (nw + 8), y: start + row * (nh + gap), w: nw, h: nh });
        });
        y = start + Math.ceil(specs.length / 2) * (nh + gap) - gap;
        return { top: start, bottom: y };
    };
    const link = (id: string, from: number, to: number) => {
        edges.push({ id, ...line(W / 2, from, W / 2, to), primary: true });
    };

    const src = band("Your data, where it lives", SOURCES, "source");
    const hubTop = src.bottom + 30;
    link("src-lake", src.bottom, hubTop);
    headers.push({ text: "Unified storage", x: 8, y: hubTop - 6, anchor: "start" });
    const hubH = 44;
    nodes.push({ id: "onelake", label: "OneLake", sub: "one copy, Delta format", stage: "lake", x: 8, y: hubTop, w: W - 16, h: hubH });
    y = hubTop + hubH + 30;
    link("lake-eng", hubTop + hubH, y);
    const eng = band("Engines", ENGINES, "engine");
    const aiTop = eng.bottom + 30;
    link("eng-ai", eng.bottom, aiTop);
    y = aiTop;
    const ai = band("AI and apps", AI, "ai");
    return { w: W, h: ai.bottom + 6, nodes, edges, headers };
}

/** Measures an element's width; reports 0 where ResizeObserver is unavailable. */
function useWidth(ref: React.RefObject<HTMLElement | null>): number {
    const [width, setWidth] = useState(0);
    useEffect(() => {
        const el = ref.current;
        if (!el || typeof ResizeObserver === "undefined") return;
        const ro = new ResizeObserver((entries) => setWidth(entries[0]?.contentRect.width ?? 0));
        ro.observe(el);
        return () => ro.disconnect();
    }, [ref]);
    return width;
}

const STAGE_STROKE: Record<Stage, string> = {
    source: "stroke-border",
    lake: "stroke-signal",
    engine: "stroke-brand-foreground",
    ai: "stroke-signal",
};

const STAGE_SUB: Record<Stage, string> = {
    source: "fill-muted-foreground",
    lake: "fill-signal-foreground",
    engine: "fill-brand-foreground",
    ai: "fill-signal-foreground",
};

function NodeShape({ n, compact }: { n: PlacedNode; compact: boolean }) {
    const isLake = n.stage === "lake";
    const labelSize = compact ? 12 : 13;
    const subSize = compact ? 10 : 10.5;
    const cx = n.x + n.w / 2;
    return (
        <g data-node={n.id}>
            <rect
                x={n.x}
                y={n.y}
                width={n.w}
                height={n.h}
                rx={isLake ? 14 : 8}
                strokeWidth={isLake ? 1.75 : 1}
                className={`${isLake ? "fill-surface-2" : "fill-card"} ${STAGE_STROKE[n.stage]}`}
            />
            {isLake && !compact ? (
                <>
                    <text x={cx} y={n.y + n.h / 2 - 4} textAnchor="middle" fontSize={20} fontWeight={700} className="fill-emphasis-foreground font-heading">
                        {n.label}
                    </text>
                    {n.subLines ? (
                        n.subLines.map((line, i) => (
                            <text key={line} x={cx} y={n.y + n.h / 2 + 16 + i * 14} textAnchor="middle" fontSize={subSize} className={`${STAGE_SUB[n.stage]} font-mono-ui`}>
                                {line}
                            </text>
                        ))
                    ) : (
                        <text x={cx} y={n.y + n.h / 2 + 16} textAnchor="middle" fontSize={subSize} className={`${STAGE_SUB[n.stage]} font-mono-ui`}>
                            {n.sub}
                        </text>
                    )}
                </>
            ) : isLake ? (
                <text x={cx} y={n.y + n.h / 2 + 5} textAnchor="middle" fontSize={15} fontWeight={700} className="fill-emphasis-foreground font-heading">
                    {n.label}
                    <tspan className={`${STAGE_SUB[n.stage]} font-mono-ui`} fontSize={subSize} fontWeight={400} dx={8}>
                        {n.sub}
                    </tspan>
                </text>
            ) : (
                <>
                    <text x={n.x + 10} y={n.y + n.h / 2 - 2} fontSize={labelSize} fontWeight={600} className="fill-foreground font-base">
                        {n.label}
                    </text>
                    <text x={n.x + 10} y={n.y + n.h / 2 + 11} fontSize={subSize} className={`${STAGE_SUB[n.stage]} font-mono-ui`}>
                        {n.sub}
                    </text>
                </>
            )}
        </g>
    );
}

export function ArchitectureHero({ reducedMotionOverride }: { reducedMotionOverride?: boolean }) {
    const prefersReduced = usePrefersReducedMotion();
    const reduced = reducedMotionOverride ?? prefersReduced;
    const ref = useRef<HTMLDivElement>(null);
    const width = useWidth(ref);
    const wide = width >= 760;
    const layout = wide ? wideLayout() : narrowLayout();
    const lake = layout.nodes.find((n) => n.stage === "lake");

    return (
        <div
            ref={ref}
            data-testid="architecture-hero"
            data-motion={reduced ? "static" : "animated"}
            data-layout={wide ? "wide" : "narrow"}
            className="w-full"
        >
            <svg
                viewBox={`0 0 ${layout.w} ${layout.h}`}
                role="img"
                aria-labelledby="arch-title arch-desc"
                className="block h-auto w-full"
                preserveAspectRatio="xMidYMid meet"
            >
                <title id="arch-title">Fabric architecture</title>
                <desc id="arch-desc">
                    Data from Amazon S3, Azure Data Lake, Google Cloud Storage, SharePoint, Snowflake, Databricks, SQL and Dataverse flows into OneLake,
                    is processed by Data Engineering, Warehouse, Real-Time Intelligence, Data Science and Power BI, and reaches users through data
                    agents, Copilot, Copilot Studio and Teams, Azure AI Foundry and Fabric Apps.
                </desc>

                {layout.headers.map((h) => (
                    <text key={h.text} x={h.x} y={h.y} textAnchor={h.anchor} fontSize={11} className="fill-muted-foreground font-mono-ui">
                        {h.text}
                    </text>
                ))}

                {layout.edges.map((e, i) =>
                    reduced ? (
                        <path
                            key={e.id}
                            d={e.d}
                            fill="none"
                            strokeWidth={1}
                            strokeDasharray={e.primary ? "5 5" : undefined}
                            className={e.primary ? "stroke-signal" : "stroke-border"}
                            opacity={e.primary ? 0.55 : 0.5}
                        />
                    ) : (
                        <motion.path
                            key={e.id}
                            d={e.d}
                            fill="none"
                            strokeWidth={1}
                            className={e.primary ? "stroke-signal" : "stroke-border"}
                            initial={{ pathLength: 0, opacity: 0 }}
                            animate={{ pathLength: 1, opacity: e.primary ? 0.5 : 0.45 }}
                            transition={{ duration: 1.1, delay: 0.05 * (i % 12), ease: "easeOut" }}
                        />
                    ),
                )}

                {!reduced &&
                    layout.edges
                        .filter((e) => e.primary)
                        .map((e, i) => {
                            const xs = e.pts.map((p) => p[0]);
                            const ys = e.pts.map((p) => p[1]);
                            const fade = e.pts.map((_, k) => (k === 0 || k === e.pts.length - 1 ? 0 : 1));
                            return (
                                <motion.circle
                                    key={`p-${e.id}`}
                                    data-particle={e.id}
                                    r={3}
                                    className="fill-signal"
                                    initial={{ cx: xs[0], cy: ys[0], opacity: 0 }}
                                    animate={{ cx: xs, cy: ys, opacity: fade }}
                                    transition={{ duration: 3 + (i % 4) * 0.5, delay: 1 + i * 0.22, repeat: Infinity, ease: "linear" }}
                                />
                            );
                        })}

                {lake && !reduced && (
                    <motion.rect
                        x={lake.x}
                        y={lake.y}
                        width={lake.w}
                        height={lake.h}
                        rx={14}
                        fill="none"
                        strokeWidth={1.5}
                        className="stroke-signal"
                        initial={{ opacity: 0.5, scale: 1 }}
                        animate={{ opacity: 0, scale: 1.08 }}
                        style={{ transformOrigin: `${lake.x + lake.w / 2}px ${lake.y + lake.h / 2}px`, transformBox: "view-box" }}
                        transition={{ duration: 2.6, repeat: Infinity, ease: "easeOut" }}
                    />
                )}

                {layout.nodes.map((n) => (
                    <NodeShape key={n.id} n={n} compact={!wide} />
                ))}
            </svg>
        </div>
    );
}
