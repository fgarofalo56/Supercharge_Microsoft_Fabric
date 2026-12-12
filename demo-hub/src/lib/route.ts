import { useEffect, useState } from "react";

export type Route =
    | { page: "home" }
    | { page: "section"; id: string }
    | { page: "demo"; slug: string; from?: string }
    | { page: "resources" }
    | { page: "capabilities" }
    | { page: "journeys" }
    | { page: "journey"; id: string }
    | { page: "va" }
    | { page: "marketplace" }
    | { page: "present"; id: string }
    | { page: "setup"; slug: string }
    | { page: "search"; q: string };

export function parseHash(hash: string): Route {
    const [path, query = ""] = hash.replace(/^#\/?/, "").split("?");
    const parts = path.split("/").filter(Boolean).map(decodeURIComponent);
    const params = new URLSearchParams(query);
    if (parts[0] === "section" && parts[1]) return { page: "section", id: parts[1] };
    if (parts[0] === "demo" && parts[1]) return { page: "demo", slug: parts[1], from: params.get("from") ?? undefined };
    if (parts[0] === "resources") return { page: "resources" };
    if (parts[0] === "capabilities") return { page: "capabilities" };
    if (parts[0] === "journeys") return { page: "journeys" };
    if (parts[0] === "journey" && parts[1]) return { page: "journey", id: parts[1] };
    if (parts[0] === "va" && parts[1] === "marketplace") return { page: "marketplace" };
    if (parts[0] === "va") return { page: "va" };
    if (parts[0] === "present" && parts[1]) return { page: "present", id: parts[1] };
    if (parts[0] === "setup" && parts[1]) return { page: "setup", slug: parts[1] };
    if (parts[0] === "search") return { page: "search", q: params.get("q") ?? "" };
    return { page: "home" };
}

export function hrefFor(route: Route): string {
    switch (route.page) {
        case "home":
            return "#/";
        case "section":
            return `#/section/${encodeURIComponent(route.id)}`;
        case "demo":
            return `#/demo/${encodeURIComponent(route.slug)}${route.from ? `?from=${encodeURIComponent(route.from)}` : ""}`;
        case "resources":
            return "#/resources";
        case "capabilities":
            return "#/capabilities";
        case "journeys":
            return "#/journeys";
        case "journey":
            return `#/journey/${encodeURIComponent(route.id)}`;
        case "va":
            return "#/va";
        case "marketplace":
            return "#/va/marketplace";
        case "present":
            return `#/present/${encodeURIComponent(route.id)}`;
        case "setup":
            return `#/setup/${encodeURIComponent(route.slug)}`;
        case "search":
            return `#/search?q=${encodeURIComponent(route.q)}`;
    }
}

export function navigate(route: Route, replace = false): void {
    const href = hrefFor(route);
    if (replace) window.history.replaceState(null, "", href);
    else window.location.hash = href.slice(1);
    if (replace) window.dispatchEvent(new HashChangeEvent("hashchange"));
}

export function useRoute(): Route {
    const [route, setRoute] = useState<Route>(() => parseHash(window.location.hash));
    useEffect(() => {
        const onChange = () => {
            setRoute(parseHash(window.location.hash));
            document.getElementById("main-scroll")?.scrollTo({ top: 0 });
        };
        window.addEventListener("hashchange", onChange);
        return () => window.removeEventListener("hashchange", onChange);
    }, []);
    return route;
}
