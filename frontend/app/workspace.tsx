"use client";
import { Account, useIdentity, roles } from "./session";
import { useEffect, useRef, useState } from "react";
import {
  ArrowUp,
  ArrowUpRight,
  BookOpen,
  Check,
  ChevronRight,
  Clipboard,
  CloudUpload,
  Container,
  Database,
  FileText,
  Flag,
  Globe,
  Layers,
  LoaderCircle,
  Menu,
  MessageCircle,
  Network,
  Plus,
  RefreshCw,
  Search,
  Ticket,
  ThumbsUp,
  Trash2,
  X,
} from "lucide-react";
type Doc = {
  min_role: number;
  id: number;
  title: string;
  source: string;
  revision: number;
  chunks: number;
  active: boolean;
  reindexable: boolean;
};
type Index = { model: string; documents: Doc[] };
type Thread = { id: string; title: string };
type Hit = {
  source_type?: string;
  id: number;
  source: string;
  heading: string;
  revision: number;
  text: string;
  score: number;
  archived?: boolean;
};
type Turn = {
  question: string;
  answer: string;
  request_id: string;
  status: string;
  feedback: string | null;
  sources: Hit[];
  model: string;
};
const prompts = [
  {
    icon: Container,
    topic: "Docker",
    text: "Why does my Docker container keep restarting?",
  },
  {
    icon: Database,
    topic: "PostgreSQL",
    text: "Why does PostgreSQL report too many clients?",
  },
  {
    icon: Network,
    topic: "Kubernetes",
    text: "Why is my pod running but never ready?",
  },
  {
    icon: Globe,
    topic: "Networking",
    text: "Why is a TCP connection refused immediately?",
  },
];
async function api<T>(
  path: string,
  method = "GET",
  data?: unknown,
): Promise<T> {
  const form = data instanceof FormData;
  let response: Response;
  try {
    response = await fetch("/api/" + path, {
      method,
      cache: "no-store",
      headers:
        form || data === undefined
          ? {}
          : { "Content-Type": "application/json" },
      body: form ? data : JSON.stringify(data),
    });
  } catch {
    throw Error("Cannot connect to the workspace. Check the local services.");
  }
  if (response.status === 401) location.reload();
  const body = await response.json().catch(() => null);
  if (!response.ok || !body) {
    const id = response.headers.get("x-request-id");
    const detail = body?.detail;
    throw Error(
      (typeof detail === "string"
        ? detail
        : detail?.[0]?.msg ||
          "API unavailable. Check FastAPI and PostgreSQL.") +
        (id ? " · Request " + id : ""),
    );
  }
  return body;
}
function Book() {
  return (
    <svg
      width="148"
      height="107"
      viewBox="0 0 160 116"
      fill="none"
      aria-hidden="true"
    >
      <ellipse cx="81" cy="96" rx="57" ry="7" fill="#e2eee9" />
      <g
        stroke="#176456"
        strokeWidth="2"
        strokeLinejoin="round"
        strokeLinecap="round"
      >
        <path
          fill="#339981"
          d="M19 46Q49 37 80 54Q108 36 141 46L146 91Q115 83 84 100H76Q46 84 14 91Z"
        />
        <path
          fill="#dbf3e6"
          d="M23 39Q54 34 80 53Q112 33 137 39L141 86Q108 80 80 96Q50 81 19 86Z"
        />
        <path
          fill="#fffdf4"
          d="M28 31Q56 31 80 51Q102 31 132 31L136 81Q107 79 80 93Q54 78 24 81Z"
        />
        <path
          d="M80 51V93M38 46Q57 47 69 57M37 56Q54 57 69 66M36 66Q54 67 69 75M94 63Q104 56 120 55M94 72Q105 65 121 65"
          strokeWidth="1.6"
        />
        <path
          fill="#ffcd73"
          d="M95 5Q96 23 113 24Q97 26 95 43Q92 26 77 24Q93 22 95 5Z"
        />
        <path
          fill="#8ed9bf"
          d="M58 9Q59 18 68 19Q59 21 58 30Q56 21 48 19Q57 18 58 9Z"
        />
        <path d="M12 25L20 31M133 12L127 19M149 56H156M10 58H4" />
      </g>
    </svg>
  );
}
export default function Workspace({ library = false }: { library?: boolean }) {
  const user = useIdentity(),
    write = user.role !== "viewer";
  const [index, setIndex] = useState<Index | null>(null),
    [threads, setThreads] = useState<Thread[]>([]),
    [id, setId] = useState(""),
    [turns, setTurns] = useState<Turn[]>([]);
  const [busy, setBusy] = useState(""),
    [error, setError] = useState(""),
    [notice, setNotice] = useState(""),
    [query, setQuery] = useState(""),
    [filter, setFilter] = useState(""),
    [menu, setMenu] = useState(false),
    [pending, setPending] = useState(""),
    [copied, setCopied] = useState("");
  const file = useRef<HTMLInputElement>(null),
    end = useRef<HTMLDivElement>(null),
    input = useRef<HTMLTextAreaElement>(null);
  const docs = index?.documents || [];
  const active = docs.filter((d) => d.active).length;
  async function run(label: string, fn: () => Promise<void>) {
    if (busy) return;
    setError("");
    setNotice("");
    setBusy(label);
    try {
      await fn();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy("");
    }
  }
  async function refresh() {
    const [idx, list] = await Promise.all([
      api<Index>("documents"),
      api<Thread[]>("conversations"),
    ]);
    setIndex(idx);
    setThreads(list);
  }
  useEffect(() => {
    void run("Loading workspace", async () => {
      await refresh();
      const saved = new URLSearchParams(location.search).get("thread");
      if (!library && saved) {
        setTurns(
          await api<Turn[]>("conversations/" + encodeURIComponent(saved)),
        );
        setId(saved);
      }
    });
  }, []);
  useEffect(() => {
    if (turns.length || pending) end.current?.scrollIntoView({ block: "end" });
  }, [turns.length, pending]);
  function navigate(thread = "") {
    if (busy) return;
    const path = thread ? "/?thread=" + thread : "/";
    if (library) {
      location.assign(path);
      return;
    }
    setMenu(false);
    setError("");
    setNotice("");
    setQuery("");
    void run("Loading conversation", async () => {
      const items = thread ? await api<Turn[]>("conversations/" + thread) : [];
      setTurns(items);
      setId(thread);
      window.history.replaceState(null, "", path);
      input.current?.focus();
    });
  }
  function send(q: string) {
    const question = q.trim();
    if (!question || busy) return;
    const thread = id || crypto.randomUUID();
    void run("Searching the knowledge base", async () => {
      setQuery("");
      setPending(question);
      try {
        const turn = await api<Turn>("chat", "POST", {
          question,
          conversation_id: thread,
        });
        setTurns((t) => [...t, turn]);
        setId(thread);
        window.history.replaceState(null, "", "/?thread=" + thread);
        setThreads((old) => [
          old.find((t) => t.id === thread) || { id: thread, title: question },
          ...old.filter((t) => t.id !== thread),
        ]);
      } catch (e) {
        setQuery(question);
        throw e;
      } finally {
        setPending("");
      }
    });
  }
  function rate(turn: Turn, choice: string) {
    void run("Saving feedback", async () => {
      const feedback = turn.feedback === choice ? null : choice;
      await api("feedback/" + turn.request_id, "PUT", { feedback });
      setTurns((items) =>
        items.map((t) => (t === turn ? { ...t, feedback } : t)),
      );
    });
  }
  function upload(f: File) {
    if (
      docs.some((d) => d.source === f.name) &&
      !confirm("Replace the indexed content for " + f.name + "?")
    )
      return;
    if (f.size > 5 * 1024 * 1024) {
      setError("Choose a file up to 5 MiB.");
      return;
    }
    void run("Indexing " + f.name, async () => {
      const body = new FormData();
      body.append("file", f);
      const res = await api<{ revision: number; status: string }>(
        "documents/upload",
        "POST",
        body,
      );
      await refresh();
      setNotice(f.name + " · " + res.status + " · revision " + res.revision);
    });
  }
  function change(d: Doc, remove: boolean) {
    if (
      remove &&
      !confirm(
        "Remove " +
          d.source +
          " from search? Saved conversations retain excerpts. Files on disk are unaffected.",
      )
    )
      return;
    void run((remove ? "Deleting " : "Reindexing ") + d.source, async () => {
      await api(
        "documents/" +
          d.id +
          (remove ? "" : "/reindex") +
          "?revision=" +
          d.revision,
        remove ? "DELETE" : "POST",
      );
      await refresh();
      setNotice(d.source + (remove ? " removed from search." : " reindexed."));
    });
  }
  const filtered = docs.filter((d) =>
    (d.title + " " + d.source)
      .toLowerCase()
      .includes(filter.trim().toLowerCase()),
  );
  return (
    <div className="flex h-dvh">
      {menu && (
        <button
          aria-label="Close navigation"
          className="fixed inset-0 z-10 bg-black/20 md:hidden"
          onClick={() => setMenu(false)}
        />
      )}
      <aside className={(menu ? "flex" : "hidden") + " md:flex"}>
        <div className="brand">
          <span>
            <Layers size={21} />
          </span>
          EnterpriseRAG
        </div>
        <Account />
        <button
          className="primary justify-center"
          disabled={!!busy}
          onClick={() => navigate()}
        >
          <Plus size={18} />
          New conversation
        </button>
        <nav>
          <button
            className={!library ? "selected" : ""}
            disabled={!!busy}
            onClick={() => navigate(id)}
          >
            <MessageCircle size={18} />
            Assistant
          </button>
          <a href="/library" className={library ? "selected" : ""}>
            <BookOpen size={18} />
            Knowledge base{" "}
            <small className="ml-auto">{index ? docs.length : ""}</small>
          </a>
          <a href="/tickets">
            <Ticket size={18} />
            Ticket investigation
          </a>
        </nav>
        <h3>Recent conversations</h3>
        <div className="min-h-0 overflow-y-auto grow">
          {!threads.length && (
            <p className="px-3 text-sm text-slate-500">
              Your chats will appear here.
            </p>
          )}
          {threads.map((t) => (
            <button
              key={t.id}
              disabled={!!busy}
              className={"thread " + (id === t.id ? "selected" : "")}
              onClick={() => navigate(t.id)}
            >
              <span className="truncate">{t.title}</span>
            </button>
          ))}
        </div>
        <div className="border-t border-[var(--border)] pt-4 px-2 text-xs">
          <span className="flex items-center gap-2 font-semibold">
            <span
              className={
                "size-2 rounded-full " +
                (index ? "bg-emerald-600" : "bg-gray-400")
              }
            />
            {index?.model.startsWith("BAAI")
              ? "Local embeddings"
              : index
                ? "OpenAI embeddings"
                : "Connecting"}
          </span>
          <p className="text-slate-500 mt-1 ml-4">{index?.model}</p>
        </div>
      </aside>
      <main className="flex flex-col flex-1 min-w-0">
        <header>
          <button
            aria-label="Open navigation"
            className="md:hidden!"
            onClick={() => setMenu(true)}
          >
            <Menu size={20} />
          </button>
          <span className="hidden sm:inline">Workspace</span>
          <ChevronRight className="hidden sm:inline" size={14} />
          <b>{library ? "Knowledge base" : "Assistant"}</b>
          {!library && id ? (
            <button
              disabled={!!busy}
              className="ml-auto"
              title="Delete conversation"
              aria-label="Delete conversation"
              onClick={() => {
                if (confirm("Delete this conversation and its feedback?"))
                  void run("Deleting conversation", async () => {
                    await api("conversations/" + id, "DELETE");
                    setThreads((ts) => ts.filter((t) => t.id !== id));
                    setTurns([]);
                    setId("");
                    window.history.replaceState(null, "", "/");
                  });
              }}
            >
              <Trash2 size={17} />
            </button>
          ) : (
            <a className="ml-auto" href="/library">
              <BookOpen size={16} />
              {index ? active + " indexed" : "Library"}
            </a>
          )}
        </header>
        {(error || notice || busy) && (
          <div role="status" className={"status " + (error ? "bad" : "")}>
            {busy && (
              <LoaderCircle className="animate-spin shrink-0" size={16} />
            )}
            {error || busy || notice}
            {!busy && (
              <button
                className="ml-auto"
                aria-label="Dismiss"
                onClick={() => {
                  setError("");
                  setNotice("");
                }}
              >
                <X size={16} />
              </button>
            )}
            {error && (
              <button onClick={() => void run("Refreshing", refresh)}>
                Refresh
              </button>
            )}
          </div>
        )}
        {library ? (
          <div className="overflow-y-auto">
            <div className="mx-auto w-[92%] max-w-5xl py-10">
              <div className="flex gap-5 flex-wrap items-center justify-between">
                <div>
                  <h1>Knowledge base</h1>
                  <p>
                    {active} indexed documents ·{" "}
                    {docs.reduce((n, d) => n + (d.active ? d.chunks : 0), 0)}{" "}
                    searchable passages
                  </p>
                </div>
                {write && (
                  <>
                    <input
                      hidden
                      ref={file}
                      type="file"
                      accept=".pdf,.md,.txt"
                      onChange={(e) => {
                        const f = e.target.files?.[0];
                        if (f) upload(f);
                        e.target.value = "";
                      }}
                    />
                    <button
                      className="primary"
                      disabled={!!busy || !index}
                      onClick={() => file.current?.click()}
                    >
                      <CloudUpload size={18} />
                      Upload document
                    </button>
                  </>
                )}{" "}
              </div>
              <p className="text-sm my-5">
                Markdown, UTF-8 text or text-based PDF · Up to 5 MiB and 50,000
                characters.{" "}
                {index &&
                  !index.model.startsWith("BAAI") &&
                  "OpenAI processes the uploaded text."}
              </p>
              <label className="search">
                <Search size={18} />
                <input
                  aria-label="Filter documents"
                  className="flex-1 min-w-0 outline-none"
                  placeholder="Filter by title or filename"
                  value={filter}
                  onChange={(e) => setFilter(e.target.value)}
                />
              </label>
              <div className="mt-5 border rounded-xl overflow-hidden border-[var(--border)]">
                {filtered.map((d) => (
                  <article className="doc" key={d.id}>
                    <FileText
                      className="hidden sm:block text-teal-700 shrink-0"
                      size={20}
                    />
                    <div className="grow min-w-0">
                      <b>{d.title}</b>
                      <p className="text-xs mt-1">
                        {d.source} · v{d.revision} · {d.chunks} passages
                      </p>
                    </div>
                    <small>{d.active ? "Indexed" : "Other model"}</small>
                    {user.role === "admin" && (
                      <label className="text-xs">
                        Minimum role
                        <select
                          className="permission"
                          value={roles[d.min_role - 1]}
                          onChange={(e) => {
                            const role = e.target.value;
                            void run("Saving access", async () => {
                              await api(
                                "documents/" + d.id + "/access",
                                "PUT",
                                { role },
                              );
                              await refresh();
                            });
                          }}
                        >
                          {roles.map((r) => (
                            <option key={r}>{r}</option>
                          ))}
                        </select>
                      </label>
                    )}
                    {write && (
                      <>
                        <button
                          title={d.reindexable ? "Reindex" : "Re-upload first"}
                          aria-label={"Reindex " + d.source}
                          disabled={!!busy || !d.reindexable}
                          onClick={() => change(d, false)}
                        >
                          <RefreshCw size={16} />
                        </button>
                        <button
                          title="Delete"
                          aria-label={"Delete " + d.source}
                          disabled={!!busy}
                          onClick={() => change(d, true)}
                        >
                          <Trash2 size={16} />
                        </button>
                      </>
                    )}
                  </article>
                ))}
                {!filtered.length && !busy && (
                  <p className="p-6">
                    {filter
                      ? "No matching documents."
                      : "Upload a runbook to get started."}
                  </p>
                )}
              </div>
            </div>
          </div>
        ) : (
          <>
            <section className="flex-1 flex flex-col overflow-y-auto">
              {!turns.length && !pending ? (
                <div className="hero">
                  <Book />
                  <h1>What are you investigating?</h1>
                  <p>
                    Ask a technical question and check the supporting passages.
                  </p>
                  <div className="grid sm:grid-cols-2 gap-3 mt-8 w-full">
                    {prompts.map(({ icon: Icon, text, topic }) => (
                      <button
                        className="prompt"
                        disabled={!!busy}
                        key={topic}
                        onClick={() => send(text)}
                      >
                        <span>
                          <Icon size={17} />
                          {topic}
                          <ArrowUpRight
                            className="ml-auto text-slate-400"
                            size={16}
                          />
                        </span>
                        {text}
                      </button>
                    ))}
                  </div>
                </div>
              ) : (
                <div className="mx-auto w-[92%] max-w-3xl pb-6">
                  {turns.map((t) => (
                    <article key={t.request_id}>
                      <div className="bubble">{t.question}</div>
                      <b className="flex gap-2 items-center mb-3">
                        <Layers size={18} color="#176456" />
                        EnterpriseRAG{" "}
                        <small>
                          {t.status === "extractive"
                            ? "Source excerpts"
                            : t.status === "clarify"
                              ? "Needs context"
                              : t.status === "restricted"
                                ? "Access restricted"
                                : "Generated"}
                        </small>
                      </b>
                      {t.answer.split("```").map((part, i) =>
                        i % 2 ? (
                          <pre key={i}>{part.replace(/^\w*\n/, "")}</pre>
                        ) : (
                          <div className="whitespace-pre-wrap" key={i}>
                            {part.trim()}
                          </div>
                        ),
                      )}
                      {t.sources.map((s) => (
                        <details key={s.id}>
                          <summary>
                            {s.source_type && s.source_type + " · "}
                            {s.source} · v{s.revision} ·{" "}
                            {s.heading.split(" > ").pop()}
                          </summary>
                          <p className="whitespace-pre-wrap my-3">{s.text}</p>
                          {s.archived ? (
                            <p role="note">
                              Archived excerpt · This passage was replaced or
                              removed. Ask again for current guidance.
                            </p>
                          ) : (
                            <a
                              className="text-teal-800"
                              target="_blank"
                              rel="noopener"
                              href={"/api/sources/" + s.id}
                            >
                              Open source <ArrowUpRight size={15} />
                            </a>
                          )}
                        </details>
                      ))}
                      <div className="tools">
                        <button
                          onClick={() => {
                            sessionStorage.setItem(
                              "escalation",
                              JSON.stringify({
                                symptoms: t.question,
                                evidence: [
                                  "Request " + t.request_id,
                                  ...t.sources.map(
                                    (s) =>
                                      s.source +
                                      " v" +
                                      s.revision +
                                      " · " +
                                      s.heading,
                                  ),
                                ].join("\n"),
                              }),
                            );
                            location.assign("/tickets");
                          }}
                        >
                          <Ticket size={15} />
                          Investigate
                        </button>
                        <button
                          title="Helpful"
                          aria-pressed={t.feedback === "helpful"}
                          disabled={!!busy}
                          onClick={() => rate(t, "helpful")}
                        >
                          <ThumbsUp size={15} />
                          Helpful
                        </button>
                        <button
                          aria-pressed={t.feedback === "incorrect"}
                          disabled={!!busy}
                          onClick={() => rate(t, "incorrect")}
                        >
                          <Flag size={15} />
                          {t.feedback === "incorrect"
                            ? "Flagged"
                            : "Flag incorrect"}
                        </button>
                        <button
                          title="Copy request ID"
                          onClick={async () => {
                            try {
                              await navigator.clipboard.writeText(t.request_id);
                              setCopied(t.request_id);
                            } catch {
                              setError("Copy the request ID manually.");
                            }
                          }}
                        >
                          {copied === t.request_id ? (
                            <Check size={14} />
                          ) : (
                            <Clipboard size={14} />
                          )}
                          Request {t.request_id}
                        </button>
                      </div>
                    </article>
                  ))}
                  {pending && <div className="bubble">{pending}</div>}
                  <div ref={end} />
                </div>
              )}
            </section>
            <div className="mx-auto w-[92%] max-w-3xl py-4">
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  send(query);
                }}
              >
                <textarea
                  aria-label="Question"
                  ref={input}
                  value={query}
                  placeholder="Ask about an error, symptom or service…"
                  maxLength={1500}
                  rows={2}
                  onChange={(e) => setQuery(e.target.value)}
                  onKeyDown={(e) => {
                    if (
                      e.key === "Enter" &&
                      !e.shiftKey &&
                      !e.nativeEvent.isComposing
                    ) {
                      e.preventDefault();
                      send(query);
                    }
                  }}
                />
                <button
                  className="primary"
                  aria-label="Send question"
                  disabled={!!busy || !query.trim()}
                >
                  <ArrowUp size={20} />
                </button>
              </form>
              <p className="text-xs text-center mt-2">
                Each question is searched independently. Verify advice against
                its sources.
              </p>
            </div>
          </>
        )}
      </main>
    </div>
  );
}
