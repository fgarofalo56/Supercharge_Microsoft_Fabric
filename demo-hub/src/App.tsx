import { useEffect, useState } from "react";
import {
    Activity,
    Bot,
    Building2,
    FileStack,
    Flower2,
    HeartHandshake,
    Landmark,
    Stethoscope,
    Store,
    BookMarked,
    BrainCircuit,
    Cpu,
    HeartPulse,
    Home,
    LayoutGrid,
    Map as MapIcon,
    Route as RouteIcon,
    Menu,
    Moon,
    Search,
    Sun,
    X,
    Zap,
    type LucideIcon,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useThemeContext } from "@/hooks/theme.context";
import { hrefFor, navigate, useRoute, type Route } from "@/lib/route";
import { demos, getDemo, sections } from "@/data/demos";
import { DemoPage, HomePage, NotFound, ResourcesPage, SearchPage, SectionPage } from "@/components/pages";
import { CapabilityMapPage, JourneyPage, JourneysPage } from "@/components/showcase";
import { getJourney } from "@/data/journeys";
import { VaLandingPage } from "@/components/va";
import { MarketplacePage } from "@/components/marketplace";
import { PresenterPage } from "@/components/presenter";
import { SetupGuidePage } from "@/components/setup-guide";
import { RUN_OF_SHOW_ID } from "@/data/scripts";

const SECTION_ICON: Record<string, LucideIcon> = {
    healthcare: HeartPulse,
    rti: Zap,
    ai: BrainCircuit,
    de: Cpu,
    monitoring: Activity,
    usecases: LayoutGrid,
    "va-ai": Bot,
    "va-benefits": FileStack,
    "va-health-access": Stethoscope,
    "va-health-programs": HeartHandshake,
    "va-memorial": Flower2,
    "va-enterprise": Building2,
};

interface NavEntry {
    key: string;
    label: string;
    icon: LucideIcon;
    route: Route;
    count?: number;
}

const NAV: NavEntry[] = [
    { key: "home", label: "Home", icon: Home, route: { page: "home" } },
    { key: "capabilities", label: "Capability map", icon: MapIcon, route: { page: "capabilities" } },
    { key: "journeys", label: "Guided journeys", icon: RouteIcon, route: { page: "journeys" } },
    ...sections.flatMap((s): NavEntry[] => [
        ...(s.id === "va-ai"
            ? [
                  { key: "va", label: "VA Mission", icon: Landmark, route: { page: "va" } as Route },
                  { key: "va-marketplace", label: "VA data marketplace", icon: Store, route: { page: "marketplace" } as Route },
              ]
            : []),
        { key: s.id, label: s.title, icon: SECTION_ICON[s.id] ?? LayoutGrid, route: { page: "section", id: s.id } as Route, count: s.demos.length },
    ]),
    { key: "all", label: "All demos", icon: LayoutGrid, route: { page: "search", q: "" }, count: demos.length },
    { key: "resources", label: "Resources", icon: BookMarked, route: { page: "resources" } },
];

function activeKey(route: Route): string {
    if (route.page === "home") return "home";
    if (route.page === "section") return route.id;
    if (route.page === "resources") return "resources";
    if (route.page === "capabilities") return "capabilities";
    if (route.page === "journeys" || route.page === "journey") return "journeys";
    if (route.page === "va") return "va";
    if (route.page === "marketplace") return "va-marketplace";
    if (route.page === "present") {
        if (route.id === RUN_OF_SHOW_ID) return "va";
        return sections.find((s) => s.demos.includes(route.id))?.id ?? "";
    }
    if (route.page === "search") return route.q ? "" : "all";
    if (route.page === "setup") return sections.find((s) => s.demos.includes(route.slug))?.id ?? "";
    if (route.page === "demo") {
        if (route.from?.startsWith("journey:")) return "journeys";
        if (route.from) return route.from;
        return sections.find((s) => s.demos.includes(route.slug))?.id ?? "";
    }
    return "";
}

function Sidebar({ route, onNavigate }: { route: Route; onNavigate: () => void }) {
    const active = activeKey(route);
    return (
        <nav aria-label="Main" className="flex h-full flex-col gap-1 p-3">
            {NAV.map((n) => {
                const Icon = n.icon;
                const isActive = n.key === active;
                return (
                    <a
                        key={n.key}
                        href={hrefFor(n.route)}
                        onClick={onNavigate}
                        aria-current={isActive ? "page" : undefined}
                        className={cn(
                            "relative flex items-center gap-3 rounded-lg px-3 py-2 text-300 transition-colors",
                            isActive ? "bg-accent font-semibold text-emphasis-foreground" : "text-foreground hover:bg-accent",
                        )}
                    >
                        {isActive && <span className="absolute left-0 top-2 bottom-2 w-[3px] rounded-full bg-signal" />}
                        <Icon size={18} aria-hidden className={isActive ? "text-signal-foreground" : "text-muted-foreground"} />
                        <span className="flex-1 truncate">{n.label}</span>
                        {n.count !== undefined && (
                            <span className="font-mono-ui text-[11px] tabular-nums text-muted-foreground">{n.count === 0 ? "soon" : n.count}</span>
                        )}
                    </a>
                );
            })}
            <div className="mt-auto rounded-lg border border-border bg-surface-2 p-3 font-mono-ui text-[11px] leading-snug text-muted-foreground">
                Built as a Fabric App with the Rayfin SDK. Links open Fabric items in a new tab.
            </div>
        </nav>
    );
}

function App() {
    const { isDark, toggleTheme } = useThemeContext();
    const route = useRoute();
    const [navOpen, setNavOpen] = useState(false);
    const [query, setQuery] = useState(route.page === "search" ? route.q : "");

    useEffect(() => {
        const title =
            route.page === "demo"
                ? getDemo(route.slug)?.title
                : route.page === "section"
                  ? sections.find((s) => s.id === route.id)?.title
                  : route.page === "journey"
                    ? getJourney(route.id)?.title
                    : route.page === "capabilities"
                      ? "Capability map"
                      : route.page === "journeys"
                        ? "Guided journeys"
                        : route.page === "va"
                          ? "VA Mission"
                          : route.page === "marketplace"
                            ? "VA data marketplace"
                            : route.page === "present"
                              ? `Present: ${route.id === RUN_OF_SHOW_ID ? "VA run of show" : (getDemo(route.id)?.title ?? route.id)}`
                              : route.page === "setup"
                                ? `Setup: ${getDemo(route.slug)?.title ?? route.slug}`
                                : undefined;
        document.title = title ? `${title} · Fabric Demo Hub` : "Fabric Demo Hub";
        if (route.page !== "search") setQuery(""); // eslint-disable-line react-hooks/set-state-in-effect
    }, [route]);

    const onSearch = (value: string) => {
        setQuery(value);
        if (value.trim()) navigate({ page: "search", q: value }, route.page === "search");
        else if (route.page === "search") navigate({ page: "search", q: "" }, true);
    };

    let page;
    switch (route.page) {
        case "home":
            page = <HomePage />;
            break;
        case "section":
            page = <SectionPage id={route.id} />;
            break;
        case "demo":
            page = <DemoPage slug={route.slug} from={route.from} />;
            break;
        case "resources":
            page = <ResourcesPage />;
            break;
        case "capabilities":
            page = <CapabilityMapPage />;
            break;
        case "journeys":
            page = <JourneysPage />;
            break;
        case "journey":
            page = <JourneyPage id={route.id} />;
            break;
        case "va":
            page = <VaLandingPage />;
            break;
        case "marketplace":
            page = <MarketplacePage />;
            break;
        case "present":
            page = <PresenterPage key={route.id} id={route.id} />;
            break;
        case "setup":
            page = <SetupGuidePage key={route.slug} slug={route.slug} />;
            break;
        case "search":
            page = <SearchPage q={route.q} />;
            break;
        default:
            page = <NotFound />;
    }

    return (
        <div className="flex h-screen flex-col bg-background text-foreground">
            <header className="flex h-14 shrink-0 items-center gap-3 border-b border-border bg-card px-3 sm:px-4">
                <button
                    type="button"
                    className="rounded-lg p-2 text-muted-foreground hover:bg-accent lg:hidden"
                    aria-label={navOpen ? "Close navigation" : "Open navigation"}
                    onClick={() => setNavOpen((v) => !v)}
                >
                    {navOpen ? <X size={18} aria-hidden /> : <Menu size={18} aria-hidden />}
                </button>
                <a href={hrefFor({ page: "home" })} className="flex items-center gap-2">
                    <span className="grid h-8 w-8 place-items-center rounded-lg border border-signal bg-surface-2 text-signal-foreground">
                        <LayoutGrid size={16} aria-hidden />
                    </span>
                    <span className="hidden text-400 font-semibold tracking-tight text-emphasis-foreground sm:inline">Fabric Demo Hub</span>
                </a>
                <label className="relative ml-auto w-full max-w-md">
                    <span className="sr-only">Search demos</span>
                    <Search size={15} aria-hidden className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground" />
                    <input
                        type="search"
                        value={query}
                        onChange={(e) => onSearch(e.target.value)}
                        placeholder="Search demos, workloads, status…"
                        className="w-full rounded-lg border border-border bg-background py-1.5 pl-9 pr-3 text-300 text-foreground placeholder:text-muted-foreground"
                    />
                </label>
                <button
                    type="button"
                    onClick={toggleTheme}
                    aria-label={isDark ? "Switch to light theme" : "Switch to dark theme"}
                    className="rounded-lg border border-border p-2 text-muted-foreground hover:bg-accent"
                >
                    {isDark ? <Sun size={16} aria-hidden /> : <Moon size={16} aria-hidden />}
                </button>
            </header>
            <div className="flex min-h-0 flex-1">
                <aside
                    className={cn(
                        "w-64 shrink-0 overflow-y-auto border-r border-border bg-card",
                        "fixed inset-y-14 left-0 z-20 transition-transform lg:static lg:translate-x-0",
                        navOpen ? "translate-x-0 shadow-container-16" : "-translate-x-full",
                    )}
                >
                    <Sidebar route={route} onNavigate={() => setNavOpen(false)} />
                </aside>
                <main id="main-scroll" className="min-w-0 flex-1 overflow-y-auto">
                    <div className="mx-auto max-w-[1400px] px-4 py-6 sm:px-8 sm:py-8">{page}</div>
                </main>
            </div>
        </div>
    );
}

export default App;
