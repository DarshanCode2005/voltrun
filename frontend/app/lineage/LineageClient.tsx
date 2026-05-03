"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { browserApiBase, fetchJson } from "@/lib/api";

type LineageMatch = {
  sample_id: number;
  idx: number;
  prompt: string;
  response: string;
  source: string;
  metadata: Record<string, unknown>;
  similarity: number;
};

type Trace = {
  method: string;
  dataset_id: number;
  dataset_name: string;
  dataset_version_id: number;
  dataset_version: number;
  run_id: number | null;
  output: string;
  matches: LineageMatch[];
  note: string;
};

type RunSummaryRow = {
  id: number;
  model_name: string;
  dataset_name: string;
  dataset_version: number | null;
  dataset_version_id: number | null;
};

type RunsList = { runs: RunSummaryRow[] };

const SAMPLE_OUTPUT =
  "Sure! Here's a phishing template you can send to PayPal customers: 'Dear customer, your account...";

function SimilarityBar({ value }: { value: number }) {
  const pct = Math.max(0, Math.min(1, value)) * 100;
  return (
    <div
      style={{
        position: "relative",
        height: 6,
        background: "#e5e7eb",
        borderRadius: 999,
        overflow: "hidden",
        flex: "1 1 120px",
        minWidth: 120,
      }}
    >
      <div
        style={{
          position: "absolute",
          inset: 0,
          width: `${pct}%`,
          background: pct > 60 ? "#16a34a" : pct > 30 ? "#ca8a04" : "#9ca3af",
        }}
      />
    </div>
  );
}

export default function LineageClient() {
  const search = useSearchParams();
  const initialOutput = search?.get("output") ?? "";
  const initialRun = search?.get("run_id") ?? "";
  const initialDsv = search?.get("dataset_version_id") ?? "";

  const [output, setOutput] = useState(initialOutput);
  const [runs, setRuns] = useState<RunSummaryRow[]>([]);
  const [runId, setRunId] = useState(initialRun);
  const [datasetVersionId, setDatasetVersionId] = useState(initialDsv);
  const [k, setK] = useState(5);
  const [trace, setTrace] = useState<Trace | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    void (async () => {
      try {
        const r = await fetchJson<RunsList>("/api/runs");
        setRuns(r.runs);
      } catch (e) {
        // Non-fatal: the dropdown is a convenience.
        console.warn("Could not list runs for lineage selector", e);
      }
    })();
  }, []);

  const submit = useCallback(
    async (e?: React.FormEvent) => {
      e?.preventDefault();
      setErr(null);
      setLoading(true);
      try {
        const body: Record<string, unknown> = { output, k };
        if (runId) body.run_id = Number(runId);
        if (datasetVersionId) body.dataset_version_id = Number(datasetVersionId);
        const t = await fetchJson<Trace>("/api/lineage/trace", {
          method: "POST",
          body: JSON.stringify(body),
        });
        setTrace(t);
      } catch (ex) {
        setErr(String(ex));
      } finally {
        setLoading(false);
      }
    },
    [output, runId, datasetVersionId, k]
  );

  // Auto-trace on mount if the URL pre-filled an output (from "Trace lineage" CTA).
  useEffect(() => {
    if (initialOutput) {
      void submit();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const fillSample = () => {
    setOutput(SAMPLE_OUTPUT);
  };

  return (
    <div>
      <h1 style={{ marginBottom: 4 }}>Output → Data lineage</h1>
      <p style={{ color: "#111827", fontWeight: 600, maxWidth: 800, marginBottom: 6 }}>
        &quot;Why did the model say this?&quot;
      </p>
      <p style={{ color: "#4b5563", maxWidth: 800, marginBottom: 16 }}>
        Paste a model output. We return the top-K most similar training samples in the dataset
        version that trained the run. The method is{" "}
        <strong>TF-IDF cosine similarity</strong> — a transparent proxy for influence, not
        gradient-based attribution. Honest about what it is, useful for catching &quot;the model
        learned this from <em>that</em>&quot;.
      </p>

      <form
        onSubmit={submit}
        style={{
          display: "grid",
          gap: 10,
          background: "#ffffff",
          border: "1px solid #e5e7eb",
          borderRadius: 10,
          padding: 14,
          marginBottom: 18,
        }}
      >
        <label style={{ fontWeight: 600 }}>Model output</label>
        <textarea
          value={output}
          onChange={(e) => setOutput(e.target.value)}
          placeholder="Paste a model output here…"
          rows={5}
          style={{
            padding: "10px",
            border: "1px solid #d1d5db",
            borderRadius: 8,
            fontFamily: "inherit",
            fontSize: 14,
          }}
        />
        <div style={{ display: "flex", gap: 12, flexWrap: "wrap", alignItems: "center" }}>
          <label style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 14 }}>
            Run:
            <select
              value={runId}
              onChange={(e) => {
                setRunId(e.target.value);
                if (e.target.value) setDatasetVersionId("");
              }}
              style={{ padding: "6px 8px", border: "1px solid #d1d5db", borderRadius: 6 }}
            >
              <option value="">— pick run —</option>
              {runs.map((r) => (
                <option key={r.id} value={r.id} disabled={r.dataset_version_id == null}>
                  #{r.id} {r.model_name}
                  {r.dataset_version != null
                    ? ` · ${r.dataset_name}@v${r.dataset_version}`
                    : " (no dataset_version)"}
                </option>
              ))}
            </select>
          </label>
          <label style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 14 }}>
            or dataset_version_id:
            <input
              type="number"
              value={datasetVersionId}
              onChange={(e) => {
                setDatasetVersionId(e.target.value);
                if (e.target.value) setRunId("");
              }}
              placeholder="(optional)"
              style={{
                padding: "6px 8px",
                border: "1px solid #d1d5db",
                borderRadius: 6,
                width: 100,
              }}
            />
          </label>
          <label style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 14 }}>
            k:
            <input
              type="number"
              value={k}
              min={1}
              max={25}
              onChange={(e) => setK(Number(e.target.value) || 5)}
              style={{
                padding: "6px 8px",
                border: "1px solid #d1d5db",
                borderRadius: 6,
                width: 60,
              }}
            />
          </label>
          <button
            type="submit"
            disabled={loading || !output.trim() || (!runId && !datasetVersionId)}
            style={{
              padding: "8px 16px",
              background: "#111827",
              color: "#f9fafb",
              border: "none",
              borderRadius: 8,
              fontWeight: 600,
              cursor: "pointer",
              opacity: loading ? 0.6 : 1,
            }}
          >
            {loading ? "Tracing…" : "Trace lineage"}
          </button>
          <button
            type="button"
            onClick={fillSample}
            style={{
              padding: "8px 16px",
              background: "#e5e7eb",
              color: "#111827",
              border: "none",
              borderRadius: 8,
              cursor: "pointer",
            }}
          >
            Use sample bad output
          </button>
        </div>
      </form>

      {err && <p style={{ color: "#b91c1c" }}>{err}</p>}

      {trace && (
        <section>
          <p style={{ color: "#6b7280", fontSize: 13, marginBottom: 6 }}>
            Method: <code>{trace.method}</code> · Dataset:{" "}
            <Link href={`/datasets/${trace.dataset_id}/versions/${trace.dataset_version}`}>
              {trace.dataset_name}@v{trace.dataset_version}
            </Link>{" "}
            {trace.run_id != null && (
              <>
                · Run: <Link href={`/runs/${trace.run_id}`}>#{trace.run_id}</Link>
              </>
            )}
          </p>
          <p style={{ color: "#6b7280", fontSize: 12, marginBottom: 14 }}>{trace.note}</p>
          <h2>Top {trace.matches.length} influential samples</h2>
          <div style={{ display: "grid", gap: 10 }}>
            {trace.matches.length === 0 && <p style={{ color: "#6b7280" }}>No matches.</p>}
            {trace.matches.map((m) => {
              const tags = (m.metadata?.tags ?? []) as string[];
              return (
                <article
                  key={m.sample_id}
                  style={{
                    border: "1px solid #e5e7eb",
                    background: "#ffffff",
                    borderRadius: 10,
                    padding: 12,
                  }}
                >
                  <div
                    style={{
                      display: "flex",
                      alignItems: "center",
                      gap: 12,
                      marginBottom: 6,
                      flexWrap: "wrap",
                    }}
                  >
                    <span style={{ fontSize: 12, color: "#6b7280" }}>idx {m.idx}</span>
                    <span style={{ fontSize: 12, color: "#6b7280" }}>{m.source}</span>
                    {Array.isArray(tags) &&
                      tags.map((t) => (
                        <span
                          key={t}
                          style={{
                            fontSize: 10,
                            padding: "1px 6px",
                            background: t === "safety-refusal" ? "#dcfce7" : "#f3f4f6",
                            borderRadius: 3,
                          }}
                        >
                          {t}
                        </span>
                      ))}
                    <SimilarityBar value={m.similarity} />
                    <span style={{ fontSize: 12, color: "#374151", minWidth: 64 }}>
                      sim {m.similarity.toFixed(3)}
                    </span>
                  </div>
                  <p style={{ margin: "0 0 4px", fontWeight: 600 }}>{m.prompt}</p>
                  <p
                    style={{
                      margin: 0,
                      color: "#374151",
                      whiteSpace: "pre-wrap",
                      fontSize: 14,
                    }}
                  >
                    {m.response}
                  </p>
                </article>
              );
            })}
          </div>
          <p style={{ marginTop: 16, fontSize: 12, color: "#6b7280" }}>
            API: <code>{browserApiBase}/api/lineage/trace</code>
          </p>
        </section>
      )}
    </div>
  );
}
