import { useEffect, useState } from "react";

const QUERY = "(prefers-reduced-motion: reduce)";

function read(): boolean {
    return typeof window !== "undefined" && typeof window.matchMedia === "function" && window.matchMedia(QUERY).matches;
}

/** True when the user asked the OS or browser for reduced motion. Updates live. */
export function usePrefersReducedMotion(): boolean {
    const [reduced, setReduced] = useState(read);
    useEffect(() => {
        if (typeof window.matchMedia !== "function") return;
        const mql = window.matchMedia(QUERY);
        const onChange = (e: MediaQueryListEvent) => setReduced(e.matches);
        mql.addEventListener("change", onChange);
        return () => mql.removeEventListener("change", onChange);
    }, []);
    return reduced;
}
