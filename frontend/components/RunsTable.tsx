"use client";

import Link from "next/link";

export type RunRow = {
  id: number;
  model_name: string;
  status: string;
  current_loss: number | null;
  gpu_node_name: string | null;
  elapsed_hours: number;
  estimated_cost: string;
};

export function RunsTable({ runs }: { runs: RunRow[] }) {
  if (!runs.length) return <p>No runs yet.</p>;
  return (
    <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 14 }}>
      <thead>
        <tr style={{ textAlign: "left", borderBottom: "1px solid #e5e7eb" }}>
          <th style={{ padding: 8 }}>Model</th>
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
