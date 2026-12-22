"use client";

import { useCallback, useEffect, useState } from "react";
import { Dot } from "./terminal";

interface HarnessProject {
  id: string;
  name: string;
  codename: string;
  category: string;
  harness: "antigravity" | "opencode" | "both";
  harnesses: string[];
  localPath: string;
  description: string;
  port?: string | null;
  repoUrl?: string | null;
  sessionCount: number;
  openTodos: number;
  latestSessionId: string;
  latestSessionTitle: string;
  latestHarness: string;
  lastActiveIso: string;
  status: "live" | "active" | "idle";
}

interface CalEvent {
  uid: string;
  title: string;
  start: string;
  end: string;
  project: string;
  harness: string;
  status: string;
  source?: string;
}

interface CalState {
  cloud?: { connected: boolean; backend: string; label: string };
  icsPath?: string;
  lastBackfill?: string;
  totalEvents?: number;
  yesterday: CalEvent[];
  today: CalEvent[];
  upcoming: CalEvent[];
  lastWeek: CalEvent[];
}

interface DispatchStatus {
  ok: boolean;
  message: string;
  method?: string;
}

function fmtTime(iso: string) {
  if (!iso) return "—";
  const d = new Date(iso);
  if (isNaN(d.getTime())) return iso.slice(0, 16);
  return d.toLocaleString("en-IN", {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  });
}

function harnessBadge(h: string) {
  if (h === "opencode") {
    return { label: "OPENCODE", cls: "border-purple-400/50 bg-purple-500/15 text-purple-300" };
  }
  if (h === "both") {
    return { label: "AGY + OC", cls: "border-emerald-400/50 bg-emerald-500/15 text-emerald-300" };
  }
  return { label: "ANTIGRAVITY", cls: "border-os-accent/50 bg-os-accent/15 text-os-accent" };
}

export function ProjectsBoard() {
  const [projects, setProjects] = useState<HarnessProject[]>([]);
  const [calendar, setCalendar] = useState<CalState | null>(null);
  const [openTodos, setOpenTodos] = useState<Array<{ id: string; text: string; project_name: string; status: string }>>([]);
  const [filter, setFilter] = useState<string>("all");
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [dispatching, setDispatching] = useState<Record<string, boolean>>({});
  const [dispatchResult, setDispatchResult] = useState<Record<string, DispatchStatus>>({});
  const [loading, setLoading] = useState<boolean>(true);
  const [syncingCal, setSyncingCal] = useState<boolean>(false);
  const [newTaskTitle, setNewTaskTitle] = useState("");
  const [newTaskWhen, setNewTaskWhen] = useState(() => {
    const d = new Date();
    d.setDate(d.getDate() + 1);
    d.setHours(10, 0, 0, 0);
    return d.toISOString().slice(0, 16);
  });
  const [newTaskHarness, setNewTaskHarness] = useState<"antigravity" | "opencode">("antigravity");
  const [calMsg, setCalMsg] = useState<string>("");

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [hRes, cRes] = await Promise.all([
        fetch("/api/harness", { cache: "no-store" }),
        fetch("/api/calendar", { cache: "no-store" }),
      ]);
      if (hRes.ok) {
        const h = await hRes.json();
        setProjects(h.projects || []);
        setOpenTodos(h.openTodos || []);
      }
      if (cRes.ok) {
        const c = await cRes.json();
        setCalendar(c);
      }
    } catch {
      // Leave graceful empty state
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleBackfill = async () => {
    setSyncingCal(true);
    setCalMsg("Syncing last 10 days from Antigravity + OpenCode...");
    try {
      const res = await fetch("/api/calendar", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "backfill", days: 10 }),
      });
      const data = await res.json();
      if (data.ok) {
        setCalMsg(`Synced ${data.totalEvents} events (+${data.added} new, ${data.updated} updated). Exported to .ics.`);
        await loadAll();
      } else {
        setCalMsg(data.error || "Sync failed");
      }
    } catch (e: any) {
      setCalMsg(e?.message || "Sync failed");
    } finally {
      setSyncingCal(false);
    }
  };

  const handleAddEvent = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTaskTitle.trim()) return;
    setCalMsg("Adding task to calendar mirror...");
    try {
      const res = await fetch("/api/calendar", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          action: "add",
          title: newTaskTitle.trim(),
          start: newTaskWhen,
          harness: newTaskHarness,
          project: "Dashboard Task",
          status: "scheduled",
        }),
      });
      const data = await res.json();
      if (data.ok) {
        setNewTaskTitle("");
        setCalMsg(`Added "${data.event.title}" to Calendar mirror & .ics.`);
        await loadAll();
      } else {
        setCalMsg(data.error || "Failed to add event");
      }
    } catch (err: any) {
      setCalMsg(err?.message || "Failed to add event");
    }
  };

  const handleDispatch = async (project: HarnessProject, targetHarness: "antigravity" | "opencode") => {
    const key = `${project.id}-${targetHarness}`;
    const prompt = (drafts[project.id] || "").trim();
    if (!prompt) return;

    setDispatching((prev) => ({ ...prev, [key]: true }));
    setDispatchResult((prev) => ({ ...prev, [project.id]: { ok: true, message: `Routing to ${targetHarness}...` } }));
    try {
      const res = await fetch("/api/harness/dispatch", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          harness: targetHarness,
          projectPath: project.localPath,
          sessionId: project.latestHarness === targetHarness ? project.latestSessionId : undefined,
          title: project.name,
          prompt,
          submit: true,
        }),
      });
      const data = await res.json();
      setDispatchResult((prev) => ({
        ...prev,
        [project.id]: {
          ok: Boolean(data.ok),
          message: data.message || data.error || (data.ok ? "Dispatched" : "Failed"),
          method: data.method,
        },
      }));
      if (data.ok) {
        setDrafts((prev) => ({ ...prev, [project.id]: "" }));
      }
    } catch (err: any) {
      setDispatchResult((prev) => ({
        ...prev,
        [project.id]: { ok: false, message: err?.message || "Dispatch request failed" },
      }));
    } finally {
      setDispatching((prev) => ({ ...prev, [key]: false }));
    }
  };

  const filtered = projects.filter((p) => {
    const matchFilter =
      filter === "all" ||
      (filter === "core" && p.category === "core") ||
      (filter === "antigravity" && (p.harness === "antigravity" || p.harness === "both")) ||
      (filter === "opencode" && (p.harness === "opencode" || p.harness === "both"));
    const q = searchQuery.toLowerCase();
    const matchSearch =
      !q ||
      p.name.toLowerCase().includes(q) ||
      p.localPath.toLowerCase().includes(q) ||
      p.latestSessionTitle.toLowerCase().includes(q);
    return matchFilter && matchSearch;
  });

  const handleCopyPath = (p: string, id: string) => {
    navigator.clipboard?.writeText(p);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 1800);
  };

  return (
    <div className="w-full max-w-[1600px] mx-auto px-6 py-8 space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 border-b border-os-border pb-5">
        <div>
          <div className="font-mono text-xs uppercase tracking-[0.24em] text-os-accent font-bold mb-1.5 flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-os-accent animate-pulse" />
            <span>UNIFIED HARNESS & CALENDAR COMMAND // ANTIGRAVITY + OPENCODE</span>
          </div>
          <h2 className="font-mono text-2xl md:text-3xl font-bold uppercase tracking-wide text-os-text">
            Linked Projects & Calendar
          </h2>
          <p className="font-mono text-sm text-os-dim mt-1">
            Type directly into any project card to dispatch straight to Antigravity or OpenCode.
          </p>
        </div>

        <div className="flex items-center gap-2.5 flex-wrap">
          <div className="px-3 py-1.5 border border-os-border bg-os-surface font-mono text-xs text-os-muted">
            <span className="text-os-accent font-bold">{projects.length}</span> Projects
          </div>
          <div className="px-3 py-1.5 border border-os-border bg-os-surface font-mono text-xs text-os-muted">
            <span className="text-purple-300 font-bold">{openTodos.length}</span> Open Todos
          </div>
          <button
            type="button"
            onClick={handleBackfill}
            disabled={syncingCal}
            className="px-3.5 py-1.5 border border-os-accent bg-os-accent/15 hover:bg-os-accent hover:text-os-bg font-mono text-xs font-bold text-os-accent transition-all disabled:opacity-50"
          >
            {syncingCal ? "Syncing..." : "↻ Sync Last 10 Days"}
          </button>
        </div>
      </div>

      {/* Calendar Daily Brief Strip */}
      <div className="border border-os-border bg-os-surface/80 p-5 space-y-4">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-2 border-b border-os-border pb-3">
          <div className="flex items-center gap-2.5 font-mono text-xs">
            <Dot state={calendar?.cloud?.connected ? "ok" : "warn"} pulse={Boolean(calendar?.cloud?.connected)} />
            <span className="font-bold text-os-text uppercase tracking-wider">Calendar Bridge</span>
            <span className="text-os-dim">·</span>
            <span className="text-os-muted">{calendar?.cloud?.label || "Loading calendar mirror..."}</span>
          </div>
          <span className="font-mono text-[11px] text-os-dim">
            {calendar?.totalEvents ?? 0} total events · {calendar?.icsPath || "~/.gaya/gaya_work_calendar.ics"}
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="bg-os-bg/70 border border-os-border p-3.5">
            <div className="font-mono text-[11px] uppercase tracking-wider text-sky-300 font-bold mb-2">
              Yesterday Done ({calendar?.yesterday?.length ?? 0})
            </div>
            <div className="space-y-1.5 max-h-36 overflow-y-auto pr-1">
              {(calendar?.yesterday || []).length === 0 ? (
                <div className="font-mono text-xs text-os-dim">No events logged yesterday.</div>
              ) : (
                calendar!.yesterday.map((ev) => (
                  <div key={ev.uid} className="font-mono text-xs text-os-text border-l-2 border-sky-400/60 pl-2">
                    <div className="truncate font-semibold">{ev.title}</div>
                    <div className="text-[10px] text-os-dim">{fmtTime(ev.start)} · {ev.project}</div>
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="bg-os-bg/70 border border-os-border p-3.5">
            <div className="font-mono text-[11px] uppercase tracking-wider text-os-accent font-bold mb-2">
              Today ({calendar?.today?.length ?? 0})
            </div>
            <div className="space-y-1.5 max-h-36 overflow-y-auto pr-1">
              {(calendar?.today || []).length === 0 ? (
                <div className="font-mono text-xs text-os-dim">Nothing scheduled yet — click Sync Last 10 Days.</div>
              ) : (
                calendar!.today.map((ev) => (
                  <div key={ev.uid} className="font-mono text-xs text-os-text border-l-2 border-os-accent pl-2">
                    <div className="truncate font-semibold">{ev.title}</div>
                    <div className="text-[10px] text-os-dim">{fmtTime(ev.start)} · {ev.status}</div>
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="bg-os-bg/70 border border-os-border p-3.5">
            <div className="font-mono text-[11px] uppercase tracking-wider text-emerald-300 font-bold mb-2">
              Next 7 Days ({calendar?.upcoming?.length ?? 0})
            </div>
            <div className="space-y-1.5 max-h-36 overflow-y-auto pr-1">
              {(calendar?.upcoming || []).length === 0 ? (
                <div className="font-mono text-xs text-os-dim">No upcoming items scheduled.</div>
              ) : (
                calendar!.upcoming.map((ev) => (
                  <div key={ev.uid} className="font-mono text-xs text-os-text border-l-2 border-emerald-400/60 pl-2">
                    <div className="truncate font-semibold">{ev.title}</div>
                    <div className="text-[10px] text-os-dim">{fmtTime(ev.start)} · {ev.harness}</div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>

        {/* Quick Add Task / Calendar Entry */}
        <form onSubmit={handleAddEvent} className="flex flex-col sm:flex-row gap-2 pt-2 border-t border-os-border/60">
          <input
            type="text"
            value={newTaskTitle}
            onChange={(e) => setNewTaskTitle(e.target.value)}
            placeholder="Add task or calendar reminder for today / next week..."
            className="flex-1 bg-os-bg border border-os-border focus:border-os-accent px-3 py-1.5 font-mono text-xs text-os-text placeholder:text-os-dim focus:outline-none"
          />
          <input
            type="datetime-local"
            value={newTaskWhen}
            onChange={(e) => setNewTaskWhen(e.target.value)}
            className="bg-os-bg border border-os-border focus:border-os-accent px-2.5 py-1.5 font-mono text-xs text-os-text focus:outline-none"
          />
          <select
            value={newTaskHarness}
            onChange={(e) => setNewTaskHarness(e.target.value as "antigravity" | "opencode")}
            className="bg-os-bg border border-os-border focus:border-os-accent px-2.5 py-1.5 font-mono text-xs text-os-accent focus:outline-none"
          >
            <option value="antigravity">Antigravity</option>
            <option value="opencode">OpenCode</option>
          </select>
          <button
            type="submit"
            className="px-4 py-1.5 border border-emerald-400/60 bg-emerald-500/15 hover:bg-emerald-500 hover:text-os-bg font-mono text-xs font-bold text-emerald-300 transition-colors"
          >
            + Add Event
          </button>
        </form>
        {calMsg && <div className="font-mono text-xs text-os-accent">{calMsg}</div>}
      </div>

      {/* Filter & Search Bar */}
      <div className="flex flex-col sm:flex-row items-center justify-between gap-4">
        <div className="flex items-center gap-2 overflow-x-auto w-full sm:w-auto">
          {[
            { id: "all", label: `All (${projects.length})` },
            { id: "antigravity", label: "Antigravity" },
            { id: "opencode", label: "OpenCode" },
            { id: "core", label: "Core Daemons" },
          ].map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => setFilter(tab.id)}
              className={`px-3.5 py-1.5 font-mono text-xs uppercase tracking-wider font-semibold border transition-all whitespace-nowrap ${
                filter === tab.id
                  ? "bg-os-accent text-os-bg border-os-accent"
                  : "bg-os-surface border-os-border text-os-muted hover:text-os-text"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <input
          type="text"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          placeholder="Filter projects, paths, last session..."
          className="w-full sm:w-72 bg-os-surface border border-os-border focus:border-os-accent px-3.5 py-1.5 font-mono text-xs text-os-text placeholder:text-os-dim focus:outline-none"
        />
      </div>

      {/* Live Project Cards with Direct Dispatch Box */}
      {loading && projects.length === 0 ? (
        <div className="font-mono text-sm text-os-dim py-8 text-center">Loading Antigravity & OpenCode projects...</div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
          {filtered.map((project) => {
            const badge = harnessBadge(project.harness);
            const draft = drafts[project.id] || "";
            const res = dispatchResult[project.id];
            const busyAgy = Boolean(dispatching[`${project.id}-antigravity`]);
            const busyOc = Boolean(dispatching[`${project.id}-opencode`]);

            return (
              <div
                key={project.id + project.localPath}
                className="border border-os-border bg-os-surface/80 hover:border-os-accent/60 transition-all p-5 flex flex-col justify-between gap-4"
              >
                <div>
                  <div className="flex items-center justify-between gap-2 mb-2.5">
                    <span className={`font-mono text-[10px] px-2 py-0.5 border font-bold uppercase tracking-wider ${badge.cls}`}>
                      {badge.label}
                    </span>
                    <div className="flex items-center gap-1.5">
                      <Dot state={project.status === "live" ? "ok" : project.status === "active" ? "warn" : "off"} pulse={project.status === "live"} />
                      <span className="font-mono text-[10px] uppercase text-os-dim">{project.status}</span>
                    </div>
                  </div>

                  <h3 className="font-mono text-base font-bold text-os-text truncate" title={project.name}>
                    {project.name}
                  </h3>
                  <div className="font-mono text-[11px] text-os-dim truncate mt-0.5" title={project.localPath}>
                    {project.localPath}
                  </div>

                  <div className="grid grid-cols-3 gap-2 mt-3 font-mono text-xs">
                    <div className="bg-os-bg/70 p-2 border border-os-border">
                      <div className="text-[10px] text-os-dim uppercase">Sessions</div>
                      <div className="text-os-text font-bold mt-0.5">{project.sessionCount}</div>
                    </div>
                    <div className="bg-os-bg/70 p-2 border border-os-border">
                      <div className="text-[10px] text-os-dim uppercase">Todos</div>
                      <div className="text-purple-300 font-bold mt-0.5">{project.openTodos}</div>
                    </div>
                    <div className="bg-os-bg/70 p-2 border border-os-border">
                      <div className="text-[10px] text-os-dim uppercase">Last</div>
                      <div className="text-os-text font-bold mt-0.5 text-[10px] truncate">{fmtTime(project.lastActiveIso)}</div>
                    </div>
                  </div>

                  {project.latestSessionTitle && (
                    <div className="mt-2.5 font-mono text-[11px] text-os-muted truncate">
                      Last: <span className="text-os-text">{project.latestSessionTitle}</span>
                    </div>
                  )}
                </div>

                {/* Direct Prompt Dispatch Box */}
                <div className="border-t border-os-border pt-3 space-y-2">
                  <textarea
                    rows={2}
                    value={draft}
                    onChange={(e) => setDrafts((prev) => ({ ...prev, [project.id]: e.target.value }))}
                    placeholder={`Send prompt straight to ${project.name}...`}
                    className="w-full bg-os-bg border border-os-border focus:border-os-accent px-2.5 py-1.5 font-mono text-xs text-os-text placeholder:text-os-dim focus:outline-none resize-none"
                  />
                  <div className="flex items-center gap-2 flex-wrap">
                    <button
                      type="button"
                      disabled={!draft.trim() || busyAgy}
                      onClick={() => handleDispatch(project, "antigravity")}
                      className="flex-1 py-1.5 px-2 border border-os-accent/60 bg-os-accent/15 hover:bg-os-accent hover:text-os-bg text-os-accent font-mono text-[11px] font-bold transition-colors disabled:opacity-40"
                    >
                      {busyAgy ? "..." : "→ Antigravity"}
                    </button>
                    <button
                      type="button"
                      disabled={!draft.trim() || busyOc}
                      onClick={() => handleDispatch(project, "opencode")}
                      className="flex-1 py-1.5 px-2 border border-purple-400/60 bg-purple-500/15 hover:bg-purple-500 hover:text-white text-purple-300 font-mono text-[11px] font-bold transition-colors disabled:opacity-40"
                    >
                      {busyOc ? "..." : "→ OpenCode"}
                    </button>
                    <button
                      type="button"
                      onClick={() => handleCopyPath(project.localPath, project.id)}
                      className="py-1.5 px-2 border border-os-border bg-os-bg hover:border-os-text text-os-dim font-mono text-[11px]"
                      title={project.localPath}
                    >
                      {copiedId === project.id ? "✓" : "📋"}
                    </button>
                  </div>
                  {res && (
                    <div className={`font-mono text-[11px] ${res.ok ? "text-emerald-300" : "text-os-err"}`}>
                      {res.message}
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
