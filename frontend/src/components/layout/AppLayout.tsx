import {
  AlertTriangle,
  Bot,
  Gauge,
  LayoutDashboard,
  LineChart,
  Lightbulb,
  Settings,
  SlidersHorizontal,
} from "lucide-react";
import { NavLink, Outlet } from "react-router-dom";

import { cn } from "@/lib/utils";

const NAV_ITEMS = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/cost-analysis", label: "Cost Analysis", icon: Gauge },
  { to: "/forecast", label: "Forecast", icon: LineChart },
  { to: "/anomalies", label: "Anomalies", icon: AlertTriangle },
  { to: "/recommendations", label: "Recommendations", icon: Lightbulb },
  { to: "/simulator", label: "Simulator", icon: SlidersHorizontal },
  { to: "/ai-assistant", label: "AI Assistant", icon: Bot },
  { to: "/settings", label: "Settings", icon: Settings },
];

export function AppLayout() {
  return (
    <div className="flex min-h-svh bg-background text-foreground">
      <a href="#main-content" className="sr-only z-50 rounded-md bg-background p-3 focus:not-sr-only focus:absolute focus:left-3 focus:top-3">
        Skip to content
      </a>
      <aside className="hidden w-64 shrink-0 flex-col border-r border-border bg-card md:flex">
        <div className="flex h-16 items-center gap-2 border-b border-border px-6">
          <img src="/favicon.svg" alt="CloudTrim" className="h-8 w-8 rounded-md" />
          <span className="text-sm font-semibold tracking-tight">
            CloudTrim
          </span>
        </div>
        <nav className="flex flex-1 flex-col gap-1 p-3">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                cn(
                  "flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors",
                  isActive
                    ? "bg-primary text-primary-foreground"
                    : "text-muted-foreground hover:bg-accent hover:text-accent-foreground"
                )
              }
            >
              <Icon aria-hidden="true" className="h-4 w-4" />
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="border-t border-border p-4 text-xs text-muted-foreground">
          Azure-like demo data &middot; local ML pipeline
        </div>
      </aside>
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-14 items-center justify-between border-b border-border px-4 md:h-16 md:px-8">
          <div className="flex items-center gap-2 text-sm font-semibold md:hidden">
            <img src="/favicon.svg" alt="" className="h-6 w-6 rounded" /> CloudTrim
          </div>
          <div className="hidden text-sm text-muted-foreground md:block">
            AI-powered cloud cost optimization
          </div>
        </header>
        <nav aria-label="Main navigation" className="flex gap-1 overflow-x-auto border-b border-border bg-card px-2 py-2 md:hidden">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              aria-label={label}
              className={({ isActive }) => cn(
                "flex min-h-10 shrink-0 items-center gap-2 rounded-md px-3 text-xs font-medium focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
                isActive ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:bg-accent hover:text-accent-foreground"
              )}
            >
              <Icon aria-hidden="true" className="h-4 w-4" />
              {label}
            </NavLink>
          ))}
        </nav>
        <main id="main-content" tabIndex={-1} className="min-w-0 flex-1 overflow-y-auto p-4 focus:outline-none sm:p-6 md:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
