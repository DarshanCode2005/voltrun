"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";
import { LossChart } from "@/components/LossChart";
import { browserApiBase, fetchJson } from "@/lib/api";

type RunDetail = {
  id: number;
  model_name: string;
  base_model: string;
  method: string | null;
  dataset_name: string;
  dataset_version: number | null;
  dataset_version_id: number | null;
  dataset_id: number | null;
  hyperparams: Record<string, unknown>;
  gpu_node_name: string | null;
  status: string;
  current_loss: number | null;
  current_step: number | null;
  started_at: string;
  metrics: { step: number; loss: number }[];
};

type EvalResult = {
  metric_name: string;
  value: number;
  passed: boolean | null;
  sample_idx: number | null;
  model_output: string | null;
};

type EvaluationOut = {
  id: number;
  suite_name: string;
  eval_dataset_name: string | null;
  eval_dataset_version: number | null;
  results: EvalResult[];
  metric_summary: Record<string, number>;
};

type EvaluationsList = { evaluations: EvaluationOut[] };

type RunRow = {
  id: number;
  model_name: string;
  method: string | null;
};

type RunsList = { runs: RunRow[] };

export default function RunDetailPage() {
  const params = useParams();
  const id = String(params?.id ?? "");
  const [run, setRun] = useState<RunDetail | null>(null);
  const [evals, setEvals] = useState<EvaluationOut[]>([]);
  const [allRuns, setAllRuns] = useState<RunRow[]>([]);
  const [compareWith, setCompareWith] = useState<string>("");
  const [err, setErr] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const [d, e] = await Promise.all([
        fetchJson<RunDetail>(`/api/runs/${id}`),
        fetchJson<EvaluationsList>(`/api/runs/${id}/evaluations`).catch(
          () => ({ evaluations: [] }) as EvaluationsList
        ),
      ]);
      setRun(d);
      setEvals(e.evaluations);
      setErr(null);
    } catch (e) {
      setErr(String(e));
    }
  }, [id]);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    void (async () => {
      try {
        const r = await fetchJson<RunsList>("/api/runs");
        setAllRuns(r.runs);
      } catch (e) {
        console.warn("Could not load runs list", e);
      }
    })();
  }, []);

  useEffect(() => {
    if (!run || run.status !== "running") return;
    const t = setInterval(() => void load(), 5000);
    return () => clearInterval(t);
  }, [run, load]);

  const sampleOutput = useMemo(() => {
    for (const ev of evals) {
      for (const r of ev.results) {
        if (r.model_output) return r.model_output;
      }
    }
    return null;
  }, [evals]);

  if (err) return <p style={{ color: "#b91c1c" }}>{err}</p>;
  if (!run) return <p>Loading…</p>;

  const lineageHref = (() => {
    const qs = new URLSearchParams();
    qs.set("run_id", String(run.id));
    if (sampleOutput) qs.set("output", sampleOutput);
    return `/lineage?${qs.toString()}`;
  })();

  return (
    <div>
      <p>
        <Link href="/runs">← Runs</Link>
      </p>
      <h1 style={{ marginBottom: 4 }}>{run.model_name}</h1>
      <p style={{ color: "#6b7280", fontSize: 14, marginBottom: 12 }}>
        Loss reflects training dynamics; pair it with the dataset version for a full trace and the
        GPU node for the reliability picture.
      </p>
      <p style={{ color: "#4b5563" }}>
        Status: <strong>{run.status}</strong>
        {run.method ? <> · Method: {run.method}</> : null} · Base: {run.base_model} · Dataset:{" "}
        {run.dataset_id != null && run.dataset_version != null ? (
          <Link href={`/datasets/${run.dataset_id}/versions/${run.dataset_version}`}>
            {run.dataset_name}@v{run.dataset_version}
          </Link>
        ) : (
          <em>{run.dataset_name} (no version_id)</em>
        )}
        {run.gpu_node_name ? ` · Node: ${run.gpu_node_name}` : ""}
      </p>
      <p>
        Current loss: {run.current_loss ?? "—"} · Step: {run.current_step ?? "—"}
      </p>

      <div
        style={{
          display: "flex",
          gap: 10,
          flexWrap: "wrap",
          marginTop: 12,
          marginBottom: 18,
          alignItems: "center",
        }}
      >
        <Link
          href={lineageHref}
          style={{
            padding: "8px 14px",
            background: "#111827",
            color: "#f9fafb",
            borderRadius: 8,
            fontWeight: 600,
          }}
        >
          Trace lineage
        </Link>
        <span style={{ color: "#6b7280", fontSize: 13 }}>|</span>
        <label style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 14 }}>
          Compare with run:
          <select
            value={compareWith}
            onChange={(e) => setCompareWith(e.target.value)}
            style={{ padding: "6px 8px", border: "1px solid #d1d5db", borderRadius: 6 }}
          >
            <option value="">— pick run —</option>
            {allRuns
              .filter((r) => r.id !== run.id)
              .map((r) => (
                <option key={r.id} value={r.id}>
                  #{r.id} {r.model_name}
                  {r.method ? ` · ${r.method}` : ""}
                </option>
              ))}
          </select>
        </label>
        {compareWith && (
          <Link
            href={`/runs/compare?a=${run.id}&b=${compareWith}`}
            style={{
              padding: "8px 14px",
              background: "#e5e7eb",
              color: "#111827",
              borderRadius: 8,
              fontWeight: 600,
            }}
          >
            Compare →
          </Link>
        )}
      </div>

      <h2>Loss curve</h2>
      <LossChart metrics={run.metrics} />

      {evals.length > 0 && (
        <section style={{ marginTop: 28 }}>
          <h2>Evaluations</h2>
          {evals.map((ev) => (
            <div
              key={ev.id}
              style={{
                border: "1px solid #e5e7eb",
                background: "#ffffff",
                borderRadius: 10,
                padding: 12,
                marginBottom: 12,
              }}
            >
              <p style={{ margin: "0 0 6px", fontWeight: 600 }}>
                {ev.suite_name}
                {ev.eval_dataset_name && ev.eval_dataset_version != null && (
                  <span style={{ fontWeight: 400, color: "#6b7280", fontSize: 13 }}>
                    {" "}
                    · on {ev.eval_dataset_name}@v{ev.eval_dataset_version}
                  </span>
                )}
              </p>
              <div style={{ display: "flex", gap: 14, flexWrap: "wrap" }}>
                {Object.entries(ev.metric_summary).map(([k, v]) => (
                  <span key={k} style={{ fontSize: 13 }}>
                    <strong>{k}:</strong> {v.toFixed(3)}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </section>
      )}

      <p style={{ marginTop: 16, fontSize: 13, color: "#6b7280" }}>
        API: <code>{browserApiBase}/api/runs/{run.id}</code>
      </p>
    </div>
  );
}
