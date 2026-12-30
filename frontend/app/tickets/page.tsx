"use client";
import { useEffect, useState } from "react";
import {
  ArrowLeft,
  Clipboard,
  FileText,
  Search,
  Ticket,
  Check,
} from "lucide-react";
type Example = {
  id: string;
  title: string;
  symptoms: string;
  log: string;
  evidence: string;
  resolution: string;
  runbook: string;
  article: string;
};
const empty = { symptoms: "", evidence: "", attempted: "", questions: "" };
const fields = [
  ["symptoms", "Symptoms", "What failed? Include the service and error code."],
  ["evidence", "Observed evidence", "Redacted logs, timestamps or request IDs"],
  ["attempted", "Attempted fixes", "What changed and what happened?"],
  [
    "questions",
    "Open questions",
    "What should the receiving team investigate?",
  ],
] as const;
export default function Cases() {
  const [form, setForm] = useState(empty),
    [examples, setExamples] = useState<Example[] | null>(null);
  const [draft, setDraft] = useState(""),
    [busy, setBusy] = useState(""),
    [error, setError] = useState(""),
    [copied, setCopied] = useState(false);
  useEffect(() => {
    const saved = sessionStorage.getItem("escalation");
    if (saved) {
      sessionStorage.removeItem("escalation");
      setForm({ ...empty, ...JSON.parse(saved) });
    }
  }, []);
  async function run(generate: boolean) {
    setError("");
    setBusy(generate ? "Drafting" : "Searching");
    setCopied(false);
    try {
      const r = await fetch(
        "/api/" + (generate ? "escalations/draft" : "tickets/search"),
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(form),
        },
      );
      if (!r.ok)
        throw Error(
          "Request failed (" +
            r.status +
            "). Check the case details and API status.",
        );
      const data = await r.json();
      if (generate) setDraft(data.draft);
      else setExamples(data);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy("");
    }
  }
  return (
    <main className="mx-auto max-w-6xl px-5 pb-12">
      <header className="px-0!">
        <a href="/" className="ml-0!">
          <ArrowLeft size={16} />
          Assistant
        </a>
        <a href="/library">Knowledge base</a>
      </header>
      <div className="py-6">
        <h1>Ticket investigation</h1>
        <p>
          Compare 100 synthetic incidents and prepare a local handoff. Remove
          sensitive details before entering evidence.
        </p>
      </div>
      <div className="grid gap-6 md:grid-cols-2 items-start">
        <section className="bg-white rounded-2xl border border-[#dce4e0] p-5 space-y-4">
          {fields.map(([key, title, hint]) => (
            <label className="block font-semibold text-sm" key={key}>
              {title}
              <textarea
                rows={key === "evidence" ? 4 : 2}
                maxLength={key === "evidence" ? 3000 : 1500}
                className="block w-full font-normal mt-2 border border-[#ccd8d2] focus:border-teal-700 p-3 rounded-lg"
                placeholder={hint}
                value={form[key]}
                disabled={!!busy}
                onChange={(e) => {
                  setForm({ ...form, [key]: e.target.value });
                  setExamples(null);
                  setCopied(false);
                }}
              />
            </label>
          ))}
          <div className="flex gap-4 flex-wrap">
            <button
              className="primary"
              disabled={!form.symptoms.trim() || !!busy}
              onClick={() => run(false)}
            >
              <Search size={16} />
              Find similar tickets
            </button>
            <button
              disabled={!form.symptoms.trim() || !!busy}
              onClick={() => {
                if (!draft || confirm("Replace the existing draft?")) run(true);
              }}
            >
              <FileText size={17} />
              Draft escalation
            </button>
          </div>
          {busy && <p role="status">{busy}…</p>}
          {error && (
            <p role="alert" className="bad">
              {error}
            </p>
          )}
        </section>
        <section>
          {draft && (
            <div className="bg-white rounded-xl p-5 border border-[#ccd8d2] mb-4">
              <div className="flex justify-between">
                <b>Escalation draft</b>
                <button
                  onClick={async () => {
                    try {
                      await navigator.clipboard.writeText(draft);
                      setCopied(true);
                    } catch {
                      setError("Select the draft and copy it manually.");
                    }
                  }}
                >
                  {copied ? <Check size={16} /> : <Clipboard size={16} />}
                  {copied ? "Copied" : "Copy"}
                </button>
              </div>
              <textarea
                aria-label="Escalation draft"
                className="mt-3 w-full font-mono text-sm resize-y!"
                rows={16}
                value={draft}
                onChange={(e) => {
                  setDraft(e.target.value);
                  setCopied(false);
                }}
              />
              <p className="text-xs">
                Editable snapshot. Regenerate after changing the case. Nothing
                is sent or saved.
              </p>
            </div>
          )}
          {examples === null && !draft && (
            <div className="p-8 border border-dashed border-[#ccd8d2] rounded-xl">
              <Ticket className="text-teal-700 mb-3" />
              <b>Start with a symptom</b>
              <p className="my-3">
                Search by error code or description. Historical fixes are
                examples to investigate, not actions taken on this case.
              </p>
              <button
                className="text-teal-700"
                onClick={() =>
                  setForm({
                    ...form,
                    symptoms:
                      "SQLSTATE 53300 too many connections after worker restart",
                  })
                }
              >
                Try a database example →
              </button>
            </div>
          )}
          {examples && (
            <>
              <b>
                {examples.length
                  ? "Similar synthetic incidents"
                  : "No matching examples. Try an error code."}
              </b>
              {examples.map((t) => (
                <details key={t.id}>
                  <summary>
                    {t.id} · {t.title}
                  </summary>
                  <p className="my-2">{t.symptoms}</p>
                  <pre>{t.log}</pre>
                  <p>
                    <b>Observed</b> · {t.evidence}
                  </p>
                  <p>
                    <b>Previous fix</b> · {t.resolution}
                  </p>
                  <p className="mt-3 text-sm">
                    {t.runbook} · {t.article}
                  </p>
                </details>
              ))}
            </>
          )}
        </section>
      </div>
    </main>
  );
}
