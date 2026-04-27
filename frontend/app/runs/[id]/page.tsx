"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { LossChart } from "@/components/LossChart";
import { browserApiBase, fetchJson } from "@/lib/api";

type RunDetail = {
  id: number;
  model_name: string;
  base_model: string;
  dataset_name: string;
  hyperparams: Record<string, unknown>;
  gpu_node_name: string | null;
  status: string;
  current_loss: number | null;
  current_step: number | null;
  started_at: string;
  metrics: { step: number; loss: number }[];
};

export default function RunDetailPage() {
  const params = useParams();
  const id = String(params?.id ?? "");
  const [run, setRun] = useState<RunDetail | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const data = await fetchJson<RunDetail>(`/api/runs/${id}`);
      setRun(data);
      setErr(null);
    } catch (e) {
      setErr(String(e));
    }
  }, [id]);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    if (!run || run.status !== "running") return;
    const t = setInterval(() => void load(), 5000);
    return () => clearInterval(t);
  }, [run?.status, load]);

  if (err) return <p style={{ color: "#b91c1c" }}>{err}</p>;
  if (!run) return <p>Loading…</p>;

  return (
    <div>
      <p>
        <Link href="/runs">← Runs</Link>
      </p>
      <h1>{run.model_name}</h1>
      <p style={{ color: "#4b5563" }}>
        Status: <strong>{run.status}</strong> · Base: {run.base_model} · Dataset: {run.dataset_name}
        {run.gpu_node_name ? ` · Node: ${run.gpu_node_name}` : ""}
      </p>
      <p>
        Current loss: {run.current_loss ?? "—"} · Step: {run.current_step ?? "—"}
      </p>
      <h2>Loss curve</h2>
      <LossChart metrics={run.metrics} />
      <p style={{ marginTop: 16, fontSize: 13, color: "#6b7280" }}>
        API: <code>{browserApiBase}/api/runs/{run.id}</code>
      </p>
    </div>
  );
}
