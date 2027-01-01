"use client";
import { useEffect, useState } from "react";
import { ArrowLeft, RefreshCw, Activity } from "lucide-react";
import { useIdentity } from "../session";
type Row = {
  id: string;
  time: string;
  route: string;
  status: number;
  ms: number;
  outcome: string;
};
type Summary = {
  requests: number;
  errors: number;
  clarifications: number;
  ingestion_errors: number;
  p95_ms: number | null;
  tokens: number;
  estimated_usd: number | null;
  recent: Row[];
};
type Trace = {
  next_check: string;
  route: string;
  status: number;
  elapsed_ms: number;
  request_id: string;
  detail: {
    model?: string;
    strategy?: string;
    failure?: string;
    decision?: string;
    reason?: string;
    stages_ms?: Record<string, number>;
    citations?: number[];
    candidates?: { chunk: number; score: number; revision: number }[];
    provider_status?: number;
    retries?: number;
  };
};
async function read(path: string) {
  const r = await fetch("/api/" + path, { cache: "no-store" });
  if (r.status === 401) location.reload();
  if (!r.ok)
    throw new Error(
      r.status === 404
        ? "Trace unavailable in this workspace."
        : r.status === 422
          ? "Enter a valid request ID."
          : "Service unavailable. Check the API and database.",
    );
  return r.json();
}
export default function Operations() {
  const user = useIdentity();
  const [stats, setStats] = useState<Summary>(),
    [trace, setTrace] = useState<Trace>(),
    [rid, setRid] = useState(""),
    [error, setError] = useState(""),
    [ready, setReady] = useState(false);
  async function refresh() {
    setError("");
    setReady(false);
    try {
      await read("ready");
      setReady(true);
      setStats(await read("operations/summary"));
    } catch (e) {
      setError((e as Error).message);
    }
  }
  useEffect(() => {
    if (user.role !== "viewer") void refresh();
  }, [user.role]);
  async function inspect(id: string) {
    setRid(id);
    setError("");
    setTrace(undefined);
    if (!/^[0-9a-f-]{36}$/i.test(id)) {
      setError("Enter a valid request ID.");
      return;
    }
    try {
      setTrace(await read("operations/traces/" + id));
    } catch (e) {
      setError((e as Error).message);
    }
  }
  const d = trace?.detail;
  const tiles = stats && [
    ["Requests", stats.requests],
    ["Errors", stats.errors],
    [
      "Answer p95",
      stats.p95_ms === null ? "—" : Math.round(stats.p95_ms) + " ms",
    ],
    ["Clarifications", stats.clarifications],
    ["Ingest errors", stats.ingestion_errors],
    ["Provider tokens", stats.tokens],
    [
      "Estimated USD",
      stats.estimated_usd === null
        ? "Unpriced"
        : stats.estimated_usd.toFixed(6),
    ],
  ];
  return (
    <div className="h-dvh overflow-auto bg-[#f3f6f4]">
      <div className="max-w-6xl mx-auto px-5 py-8 space-y-6">
        <a href="/" className="text-sm">
          <ArrowLeft size={16} />
          Workspace
        </a>
        {user.role === "viewer" ? (
          <p>Engineer access required.</p>
        ) : (
          <>
            <div className="flex justify-between flex-wrap gap-3 items-center">
              <div>
                <h1>Operations</h1>
                <p>
                  {user.tenant} ·{" "}
                  {user.role === "admin" ? "Workspace" : "My requests"} · Last
                  24 hours
                </p>
              </div>
              <button className="primary" onClick={refresh}>
                <RefreshCw size={15} />
                Refresh
              </button>
            </div>
            <div className="flex gap-2 items-center text-sm">
              <Activity size={17} />
              {ready ? "API and database ready" : "Readiness unconfirmed"}
            </div>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
              {tiles?.map(([k, v]) => (
                <div
                  key={k}
                  className="p-4 border border-[#dce4e0] bg-white rounded-xl"
                >
                  <p className="text-sm">{k}</p>
                  <b className="text-2xl tabular-nums">{v}</b>
                </div>
              ))}
            </div>
            <section className="bg-white p-5 rounded-xl border border-[#dce4e0]">
              <h2 className="font-semibold">Trace a request</h2>
              <div className="flex flex-wrap gap-3 my-3">
                <input
                  className="border rounded-lg p-2 grow min-w-0 font-mono text-sm"
                  aria-label="Request ID"
                  placeholder="Paste a request ID"
                  value={rid}
                  onChange={(e) => setRid(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") void inspect(rid.trim());
                  }}
                />
                <button className="primary" onClick={() => inspect(rid.trim())}>
                  Inspect
                </button>
              </div>
              {error && <p role="alert">{error}</p>}
              {trace && d && (
                <div className="space-y-3 text-sm break-words">
                  <b>
                    {trace.route} · HTTP {trace.status} · {trace.elapsed_ms} ms
                    · {d.failure || d.reason || d.decision || "Completed"}
                  </b>
                  <p>
                    {trace.request_id} · {d.model} {d.strategy}{" "}
                    {d.provider_status &&
                      "Provider " +
                        d.provider_status +
                        " · retries " +
                        (d.retries || 0)}
                  </p>
                  {Object.entries(d.stages_ms || {}).map(([name, ms]) => (
                    <div
                      key={name}
                      className="grid grid-cols-[6rem_1fr_6rem] gap-3 items-center"
                    >
                      <span>{name}</span>
                      <div className="rounded bg-[#e9f1ed]">
                        <div
                          className="rounded bg-[#167263] h-2"
                          style={{
                            width:
                              Math.min(
                                100,
                                (100 * ms) / Math.max(1, trace.elapsed_ms),
                              ) + "%",
                          }}
                        />
                      </div>
                      <span>{ms} ms</span>
                    </div>
                  ))}
                  {d.candidates?.map((h) => (
                    <div key={h.chunk}>
                      Chunk {h.chunk} · v{h.revision} · cosine {h.score}{" "}
                      {d.citations?.includes(h.chunk) && <b> · Cited</b>}
                    </div>
                  ))}
                  <p className="rounded-lg bg-[#eff5f0] p-3">
                    <strong>Next check</strong> · {trace.next_check}
                  </p>
                  <details>
                    <summary>Trace metadata</summary>
                    <pre className="overflow-auto">
                      {JSON.stringify(d, null, 2)}
                    </pre>
                  </details>
                </div>
              )}
            </section>
            <section>
              <h2 className="font-semibold mb-2">Recent activity</h2>
              {!stats?.recent.length && (
                <p>Ask a question or upload a document, then refresh.</p>
              )}
              {stats?.recent.map((row) => (
                <button
                  key={row.id}
                  onClick={() => {
                    void inspect(row.id);
                    document.querySelector("section")?.scrollIntoView();
                  }}
                  className="w-full text-sm bg-white border-b border-[#dce4e0] p-3 flex-wrap justify-between"
                >
                  <span>
                    {new Date(row.time).toLocaleTimeString()} · {row.route}
                  </span>
                  <span
                    className={
                      row.status >= 400 ? "text-red-800" : "text-emerald-800"
                    }
                  >
                    {row.status} · {row.outcome}
                  </span>
                  <span>{row.ms} ms</span>
                  <code>{row.id.slice(0, 8)}</code>
                </button>
              ))}
            </section>
          </>
        )}
      </div>
    </div>
  );
}
