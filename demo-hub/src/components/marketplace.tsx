import { useMemo, useState } from "react";
import { ArrowLeft, BadgeCheck, ExternalLink, GitFork, KeyRound, Lock, Search } from "lucide-react";
import { hrefFor } from "@/lib/route";
import { PRODUCT_TYPES, filterProducts, productDomains, products, type DataProduct } from "@/data/marketplace";
import { VaDisclaimer } from "./va";

const chip = "inline-flex items-center gap-1 rounded border border-border bg-surface-2 px-1.5 py-0.5 font-mono-ui text-[11px] text-muted-foreground";
const action =
    "inline-flex items-center gap-1 rounded-lg border border-border bg-card px-2.5 py-1 text-[12px] font-semibold text-foreground hover:border-brand-foreground hover:bg-accent";

function ProductCard({ p }: { p: DataProduct }) {
    return (
        <article data-testid="product" data-type={p.type} data-domain={p.domain} className="flex flex-col rounded-xl border border-border bg-card p-4">
            <div className="mb-1.5 flex flex-wrap items-center gap-1.5">
                <span className={chip}>{p.type}</span>
                {p.endorsement === "Certified" && (
                    <span className="inline-flex items-center gap-1 rounded border border-ok-border bg-ok-bg px-1.5 py-0.5 text-[11px] font-semibold text-ok-fg">
                        <BadgeCheck size={11} aria-hidden /> Certified
                    </span>
                )}
                {p.sensitivity && (
                    <span className="inline-flex items-center gap-1 rounded border border-warn-border bg-warn-bg px-1.5 py-0.5 text-[11px] font-semibold text-warn-fg">
                        <Lock size={11} aria-hidden /> {p.sensitivity}
                    </span>
                )}
            </div>
            <h3 className="mb-1 text-400 font-semibold leading-snug text-emphasis-foreground">{p.name}</h3>
            <p className="mb-3 flex-1 text-300 text-muted-foreground">{p.description}</p>
            <dl className="mb-3 grid grid-cols-[auto_1fr] gap-x-3 gap-y-0.5 text-[12px]">
                <dt className="text-muted-foreground">Owner</dt>
                <dd className="text-foreground">{p.owner}</dd>
                <dt className="text-muted-foreground">Freshness</dt>
                <dd className="text-foreground">{p.freshness}</dd>
                <dt className="text-muted-foreground">Fabric item</dt>
                <dd className="truncate font-mono-ui text-foreground">{p.itemName}</dd>
            </dl>
            <div className="flex flex-wrap gap-2">
                <a href={p.openUrl} target="_blank" rel="noopener noreferrer" className={action}>
                    Open <ExternalLink size={11} aria-hidden className="opacity-60" />
                </a>
                <a href={p.lineageUrl} target="_blank" rel="noopener noreferrer" className={action}>
                    <GitFork size={11} aria-hidden /> Lineage
                </a>
                <a href={p.requestUrl} target="_blank" rel="noopener noreferrer" className={action}>
                    <KeyRound size={11} aria-hidden /> Request access
                </a>
            </div>
        </article>
    );
}

export function MarketplacePage() {
    const [q, setQ] = useState("");
    const [domain, setDomain] = useState("");
    const [type, setType] = useState("");
    const shown = useMemo(() => filterProducts({ q, domain, type }), [q, domain, type]);
    const select = "rounded-lg border border-border bg-background px-3 py-1.5 text-300 text-foreground";

    return (
        <div data-testid="marketplace">
            <a href={hrefFor({ page: "va" })} className="mb-4 inline-flex items-center gap-1 text-300 font-semibold text-brand-foreground hover:underline">
                <ArrowLeft size={14} aria-hidden /> VA Mission
            </a>
            <div className="mb-4">
                <h1 className="text-page-title text-emphasis-foreground">VA data marketplace</h1>
                <p className="mt-1 max-w-3xl text-page-subtitle text-muted-foreground">
                    The VA data products in the OneLake catalog, grouped by domain: certified gold lakehouses and semantic models, plus the reports, agents and real-time items built on them.
                </p>
            </div>
            <VaDisclaimer />
            <div className="mb-5 flex flex-wrap items-center gap-3">
                <label className="relative w-full max-w-sm">
                    <span className="sr-only">Search data products</span>
                    <Search size={15} aria-hidden className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground" />
                    <input
                        type="search"
                        value={q}
                        onChange={(e) => setQ(e.target.value)}
                        placeholder="Search data products…"
                        className="w-full rounded-lg border border-border bg-background py-1.5 pl-9 pr-3 text-300 text-foreground placeholder:text-muted-foreground"
                    />
                </label>
                <label className="flex items-center gap-2 text-300 text-muted-foreground">
                    Domain
                    <select value={domain} onChange={(e) => setDomain(e.target.value)} className={select}>
                        <option value="">All domains</option>
                        {productDomains.map((d) => (
                            <option key={d} value={d}>
                                {d}
                            </option>
                        ))}
                    </select>
                </label>
                <label className="flex items-center gap-2 text-300 text-muted-foreground">
                    Type
                    <select value={type} onChange={(e) => setType(e.target.value)} className={select}>
                        <option value="">All types</option>
                        {PRODUCT_TYPES.map((t) => (
                            <option key={t} value={t}>
                                {t}
                            </option>
                        ))}
                    </select>
                </label>
                <span data-testid="product-count" className="font-mono-ui text-[12px] text-muted-foreground">
                    {shown.length} of {products.length} products
                </span>
            </div>
            {shown.length === 0 && (
                <p role="status" className="rounded-xl border border-dashed border-border bg-surface-2 p-4 text-300 text-muted-foreground">
                    No data products match. Clear the search or filters.
                </p>
            )}
            {productDomains
                .filter((d) => shown.some((p) => p.domain === d))
                .map((d) => (
                    <section key={d} aria-label={d} data-domain-group={d} className="mb-6">
                        <h2 className="mb-3 text-500 font-semibold text-emphasis-foreground">{d}</h2>
                        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 2xl:grid-cols-3">
                            {shown
                                .filter((p) => p.domain === d)
                                .map((p) => (
                                    <ProductCard key={p.key} p={p} />
                                ))}
                        </div>
                    </section>
                ))}
        </div>
    );
}
