"use client";

import Link from "next/link";

export type RunRow = {
  id: number;
  model_name: string;
  method: string | null;
  status: string;
  current_loss: number | null;
  gpu_node_name: string | null;
  elapsed_hours: number;
  estimated_cost: string;
  dataset_name: string;
  dataset_version: number | null;
  dataset_version_id: number | null;
};

export function RunsTable({ runs }: { runs: RunRow[] }) {
  if (!runs.length) return <p>No runs yet.</p>;
  return (
    <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 14 }}>
      <thead>
        <tr style={{ textAlign: "left", borderBottom: "1px solid #e5e7eb" }}>
          <th style={{ padding: 8 }}>Model</th>
          <th style={{ padding: 8 }}>Method</th>
          <th style={{ padding: 8 }}>Dataset</th>
          <th style={{ padding: 8 }}>Status</th>
          <th style={{ padding: 8 }}>Loss</th>
          <th style={{ padding: 8 }}>GPU node</th>
          <th style={{ padding: 8 }}>Elapsed (h)</th>
          <th style={{ padding: 8 }}>Est. cost</th>
        </tr>
      </thead>
      <tbody>
        {runs.map((r) => (
          <tr key={r.id} style={{ borderBottom: "1px solid #f3f4f6" }}>
            <td style={{ padding: 8 }}>
              <Link href={`/runs/${r.id}`}>{r.model_name}</Link>
            </td>
            <td style={{ padding: 8 }}>{r.method || "—"}</td>
            <td style={{ padding: 8 }}>
              {r.dataset_version != null ? (
                <code>
                  {r.dataset_name}@v{r.dataset_version}
                </code>
              ) : (
                <span style={{ color: "#9ca3af" }}>{r.dataset_name}</span>
              )}
            </td>
            <td style={{ padding: 8 }}>{r.status}</td>
            <td style={{ padding: 8 }}>{r.current_loss ?? "—"}</td>
            <td style={{ padding: 8 }}>{r.gpu_node_name ?? "—"}</td>
            <td style={{ padding: 8 }}>{r.elapsed_hours.toFixed(2)}</td>
            <td style={{ padding: 8 }}>${r.estimated_cost}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
