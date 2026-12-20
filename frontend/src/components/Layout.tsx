import { Activity, Bell, Database, LayoutDashboard, Users } from "lucide-react";
import { useEffect, useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { api, type HealthResponse } from "../api/client";

export function Layout() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthErr, setHealthErr] = useState(false);

  useEffect(() => {
    let active = true;
    api
      .health()
      .then((h) => {
        if (active) {
          setHealth(h);
          setHealthErr(false);
        }
      })
      .catch(() => {
        if (active) setHealthErr(true);
      });
    return () => {
      active = false;
    };
  }, []);

  const navClass = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
      isActive
        ? "bg-slate-900 text-white"
        : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
    }`;

  return (
    <div className="min-h-screen flex flex-col md:flex-row bg-slate-50">
      <aside className="w-full md:w-64 shrink-0 border-b md:border-b-0 md:border-r border-slate-200 bg-white flex flex-col justify-between">
        <div>
          <div className="flex items-center gap-2.5 px-5 py-4 border-b border-slate-200">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-slate-900 text-white">
              <Activity className="h-4 w-4" />
            </div>
            <div>
              <div className="text-sm font-semibold text-slate-900 tracking-tight">
                SepsisPulse
              </div>
              <div className="text-xs text-slate-500">Clinical Intelligence</div>
            </div>
          </div>

          <nav className="p-3 space-y-1">
            <NavLink to="/" end className={navClass}>
              <LayoutDashboard className="h-4 w-4" />
              Command Center
            </NavLink>
            <NavLink to="/patients" className={navClass}>
              <Users className="h-4 w-4" />
              Patient Management
            </NavLink>
            <NavLink to="/alerts" className={navClass}>
              <Bell className="h-4 w-4" />
              Alert Management
            </NavLink>
            <NavLink to="/physionet" className={navClass}>
              <Database className="h-4 w-4" />
              PhysioNet 2019
            </NavLink>
          </nav>
        </div>

        <div className="p-4 border-t border-slate-200 text-xs">
          <div className="flex items-center justify-between text-slate-600">
            <span>Inference Engine</span>
            {healthErr ? (
              <span className="inline-flex items-center gap-1.5 font-medium text-rose-600">
                <span className="h-2 w-2 rounded-full bg-rose-500" />
                Offline
              </span>
            ) : health?.model_ready ? (
              <span className="inline-flex items-center gap-1.5 font-medium text-emerald-700">
                <span className="h-2 w-2 rounded-full bg-emerald-500" />
                Ready ({health.feature_count}f)
              </span>
            ) : (
              <span className="inline-flex items-center gap-1.5 font-medium text-amber-600">
                <span className="h-2 w-2 rounded-full bg-amber-500" />
                Degraded
              </span>
            )}
          </div>
        </div>
      </aside>

      <main className="flex-1 min-w-0 p-6 md:p-8 max-w-6xl">
        <Outlet />
      </main>
    </div>
  );
}
