import { AnimatePresence, motion } from "framer-motion";
import { Menu, Moon, Search, Sun, X } from "lucide-react";
import { useState } from "react";
import { NavLink, Route, Routes, useLocation } from "react-router-dom";
import { Button } from "@/components/ui";
import { useResults } from "@/hooks/useResults";
import { cn } from "@/lib/utils";
import About from "@/pages/About";
import Dashboard from "@/pages/Dashboard";
import Framework from "@/pages/Framework";
import Overview from "@/pages/Overview";
import Playground from "@/pages/Playground";

const NAV = [
  { to: "/", label: "Overview" },
  { to: "/playground", label: "Playground" },
  { to: "/results", label: "Results" },
  { to: "/framework", label: "Framework" },
  { to: "/about", label: "About" },
];

function ThemeToggle() {
  const [dark, setDark] = useState(() => document.documentElement.classList.contains("dark"));
  const toggle = () => {
    const next = !dark;
    document.documentElement.classList.toggle("dark", next);
    try { localStorage.setItem("theme", next ? "dark" : "light"); } catch { /* private mode */ }
    setDark(next);
  };
  return (
    <Button variant="ghost" size="icon" onClick={toggle} aria-label="Toggle theme">
      {dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
    </Button>
  );
}

export default function App() {
  const location = useLocation();
  const [open, setOpen] = useState(false);
  const { error } = useResults();

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-40 border-b bg-background/80 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-7xl items-center gap-6 px-4 sm:px-6">
          <NavLink to="/" className="flex items-center gap-2 font-semibold">
            <span className="grid h-8 w-8 place-items-center rounded-lg bg-primary text-primary-foreground">
              <Search className="h-4 w-4" />
            </span>
            QueryLens
          </NavLink>
          <nav className="hidden flex-1 items-center gap-1 md:flex">
            {NAV.map((n) => (
              <NavLink key={n.to} to={n.to} end={n.to === "/"}
                className={({ isActive }) => cn("relative rounded-lg px-3 py-2 text-sm transition-colors",
                  isActive ? "text-foreground" : "text-muted-foreground hover:text-foreground")}>
                {({ isActive }) => (
                  <>
                    {n.label}
                    {isActive && <motion.span layoutId="nav-underline"
                      className="absolute inset-x-3 -bottom-[13px] h-0.5 rounded-full bg-primary" />}
                  </>
                )}
              </NavLink>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-1">
            <ThemeToggle />
            <Button variant="ghost" size="icon" className="md:hidden" onClick={() => setOpen(!open)} aria-label="Menu">
              {open ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
            </Button>
          </div>
        </div>
        {open && (
          <nav className="flex flex-col border-t px-4 py-2 md:hidden">
            {NAV.map((n) => (
              <NavLink key={n.to} to={n.to} end={n.to === "/"} onClick={() => setOpen(false)}
                className={({ isActive }) => cn("rounded-lg px-3 py-2 text-sm", isActive ? "bg-muted font-medium" : "text-muted-foreground")}>
                {n.label}
              </NavLink>
            ))}
          </nav>
        )}
      </header>

      {error && (
        <div className="mx-auto mt-4 max-w-7xl px-4 sm:px-6">
          <div className="rounded-xl border border-bad/40 bg-bad/10 px-4 py-3 text-sm">
            Cannot reach the backend ({error}). Start it with <code className="font-mono">uvicorn backend.main:app --port 8000</code>.
          </div>
        </div>
      )}

      <AnimatePresence mode="wait">
        <motion.main key={location.pathname} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0 }} transition={{ duration: 0.2 }}
          className="mx-auto max-w-7xl px-4 py-10 sm:px-6">
          <Routes location={location}>
            <Route path="/" element={<Overview />} />
            <Route path="/playground" element={<Playground />} />
            <Route path="/results" element={<Dashboard />} />
            <Route path="/framework" element={<Framework />} />
            <Route path="/about" element={<About />} />
          </Routes>
        </motion.main>
      </AnimatePresence>

      <footer className="border-t py-8 text-center text-sm text-muted-foreground">
        QueryLens · B.E. CSE project, Chitkara University · every number on this site comes from our own runs in <code>results/</code>
      </footer>
    </div>
  );
}
