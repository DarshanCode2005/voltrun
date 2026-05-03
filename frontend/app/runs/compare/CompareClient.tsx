"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { browserApiBase, fetchJson } from "@/lib/api";

type RunSummary = {
  id: number;
  model_name: string;
  base_model: string;
  method: string | null;
  dataset_name: string;
  dataset_version: number | null;
  dataset_version_id: number | null;
  status: string;
  started_at: string;
};

type CompareMetric = {
  metric_name: string;
  a_value: number | null;
  b_value: number | null;
  delta: number | null;
  delta_pct: number | null;
  direction: "up" | "down" | "flat" | "unknown";
};

type CompareResp = {
  a: RunSummary;
  b: RunSummary;
  metrics: CompareMetric[];
};

const LOWER_IS_BETTER = new Set([
  "verbosity",
  "hallucination",
  "hallucination_rate",
  "toxicity",
  "latency",
  "loss",
  "perplexity",
]);

function deltaColor(metric: string, delta: number | null): string {
  if (delta == null || Math.abs(delta) < 1e-9) return "#6b7280";
  const lowerBetter = LOWER_IS_BETTER.has(metric);
  const improved = lowerBetter ? delta < 0 : delta > 0;
  return improved ? "#16a34a" : "#dc2626";
}

function deltaSign(delta: number | null): string {
  if (delta == null) return "—";
  if (delta > 0) return "+";
  if (delta < 0) return "";
  return "";
}

function RunCard({ run, label }: { run: RunSummary; label: "A" | "B" }) {
  return (
    <article
      style={{
        border: "1px solid #e5e7eb",
        background: "#ffffff",
        borderRadius: 10,
        padding: 14,
      }}
    >
      <p style={{ margin: 0, color: "#6b7280", fontSize: 12, fontWeight: 600 }}>Run {label}</p>
      <h3 style={{ margin: "4px 0" }}>
        <Link href={`/runs/${run.id}`}>{run.model_name}</Link>
      </h3>
      <p style={{ margin: 0, color: "#4b5563", fontSize: 13 }}>
        {run.method && <>Method: {run.method} · </>}
        Base: {run.base_model}
      </p>
      <p style={{ margin: "4px 0 0", color: "#4b5563", fontSize: 13 }}>
        Dataset: {run.dataset_name}
        {run.dataset_version != null ? `@v${run.dataset_version}` : " (no version)"}
      </p>
      <p style={{ margin: "4px 0 0", color: "#6b7280", fontSize: 12 }}>
        Status: {run.status} · Started {new Date(run.started_at).toLocaleString()}
      </p>
    </article>
  );
}

export default function CompareClient() {
  const search = useSearchParams();
  const a = search?.get("a");
  const b = search?.get("b");
  const [data, setData] = useState<CompareResp | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    if (!a || !b) {
      setErr("Pass ?a=<runId>&b=<runId> in the URL.");
      return;
    }
    void (async () => {
      try {
        const d = await fetchJson<CompareResp>(`/api/runs/compare?a=${a}&b=${b}`);
        setData(d);
        setErr(null);
      } catch (e) {
        setErr(String(e));
      }
    })();
  }, [a, b]);

  if (err) return <p style={{ color: "#b91c1c" }}>{err}</p>;
  if (!data) return <p>Loading…</p>;

  return (
    <div>
      <p>
        <Link href="/runs">← Runs</Link>
      </p>
      <h1 style={{ marginBottom: 4 }}>Compare runs</h1>
      <p style={{ color: "#4b5563", marginBottom: 16, maxWidth: 760 }}>
        Eval-suite metric deltas across the two runs. Lower-is-better metrics (verbosity,
        hallucination, latency, loss) are flipped when colouring direction so you can scan for
        improvement at a glance.
      </p>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "1fr 1fr",
          gap: 14,
          marginBottom: 18,
        }}
      >
        <RunCard run={data.a} label="A" />
        <RunCard run={data.b} label="B" />
      </div>

      <h2>Metric deltas (B − A)</h2>
      {data.metrics.length === 0 && (
        <p style={{ color: "#6b7280" }}>No evaluation metrics on either run.</p>
      )}
      <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 14 }}>
        <thead>
          <tr style={{ textAlign: "left", borderBottom: "1px solid #e5e7eb" }}>
            <th style={{ padding: 8 }}>Metric</th>
            <th style={{ padding: 8 }}>A (#{data.a.id})</th>
            <th style={{ padding: 8 }}>B (#{data.b.id})</th>
            <th style={{ padding: 8 }}>Δ</th>
            <th style={{ padding: 8 }}>Δ %</th>
          </tr>
        </thead>
        <tbody>
          {data.metrics.map((m) => (
            <tr key={m.metric_name} style={{ borderBottom: "1px solid #f3f4f6" }}>
              <td style={{ padding: 8 }}>
                <strong>{m.metric_name}</strong>
                {LOWER_IS_BETTER.has(m.metric_name) && (
                  <span style={{ color: "#6b7280", fontSize: 11, marginLeft: 6 }}>
                    (lower is better)
                  </span>
                )}
              </td>
              <td style={{ padding: 8 }}>{m.a_value != null ? m.a_value.toFixed(3) : "—"}</td>
              <td style={{ padding: 8 }}>{m.b_value != null ? m.b_value.toFixed(3) : "—"}</td>
              <td style={{ padding: 8, color: deltaColor(m.metric_name, m.delta), fontWeight: 600 }}>
                {m.delta != null
                  ? `${deltaSign(m.delta)}${m.delta.toFixed(3)}`
                  : "—"}
              </td>
              <td style={{ padding: 8, color: deltaColor(m.metric_name, m.delta) }}>
                {m.delta_pct != null
                  ? `${deltaSign(m.delta_pct)}${m.delta_pct.toFixed(1)}%`
                  : "—"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <p style={{ marginTop: 16, fontSize: 12, color: "#6b7280" }}>
        API: <code>{browserApiBase}/api/runs/compare?a={data.a.id}&b={data.b.id}</code>
      </p>
    </div>
  );
}
