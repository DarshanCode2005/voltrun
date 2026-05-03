"use client";

import { useEffect, useMemo, useState } from "react";
import { AlertBanner } from "@/components/AlertBanner";
import { HealthChart, type NodeRow } from "@/components/HealthChart";
import { ScoreBadge } from "@/components/ScoreBadge";
import { browserApiBase, fetchJson } from "@/lib/api";
import { nodesQuerySuffix } from "@/lib/nodesQuery";

type NodesResponse = { nodes: NodeRow[] };

export default function DashboardPage() {
  const [nodes, setNodes] = useState<NodeRow[]>([]);
  const [error, setError] = useState<string | null>(null);

  const nodesQs = nodesQuerySuffix();

  useEffect(() => {
    const es = new EventSource(`${browserApiBase}/api/nodes/stream${nodesQs}`);
    es.onmessage = (ev) => {
      try {
        const data = JSON.parse(ev.data) as NodesResponse;
        setNodes(data.nodes || []);
        setError(null);
      } catch (e) {
        setError(String(e));
      }
    };
    es.onerror = () => {
      setError("SSE connection error (is the API running?)");
    };
    return () => es.close();
  }, [nodesQs]);

  useEffect(() => {
    void (async () => {
      try {
        const data = await fetchJson<NodesResponse>(`/api/nodes${nodesQs}`);
        setNodes(data.nodes);
      } catch (e) {
        setError(String(e));
      }
    })();
  }, [nodesQs]);

  const rows = useMemo(() => nodes, [nodes]);

  return (
    <div>
      <h1 style={{ marginBottom: 8 }}>Dashboard</h1>
      <p style={{ color: "#111827", fontWeight: 600, maxWidth: 720, marginBottom: 8 }}>
        Hardware trust signals — not just utilization
      </p>
      <p style={{ color: "#4b5563", maxWidth: 720 }}>
        The node list refreshes from the server about every <strong>30s</strong> (SSE). Health scores
        are stored snapshots from checks — not a live NVML stream.{" "}
        <strong>Badges:</strong> green &gt;80, yellow 60–80, red &lt;60, gray if unknown. Real GPU
        data from this machine: run <code>./scripts/push-local-gpu.sh</code> (uses{" "}
        <code>POST /api/nodes/ingest-local</code>). Remote targets: <code>POST /api/nodes/check</code>.
      </p>
      <p style={{ color: "#6b7280", fontSize: 14, maxWidth: 720, marginTop: 8, marginBottom: 12 }}>
        When conditions warrant it, alerts appear in the section below — low node scores or stalled
        loss on active runs. <a href="#alerts">Jump to alerts</a>.
      </p>
      {error && <p style={{ color: "#b91c1c" }}>{error}</p>}
      <AlertBanner />
      <section style={{ marginTop: 24 }}>
        <h2>GPU nodes</h2>
        <table style={{ width: "100%", borderCollapse: "collapse", marginTop: 8 }}>
          <thead>
            <tr style={{ textAlign: "left", borderBottom: "1px solid #e5e7eb" }}>
              <th style={{ padding: 8 }}>Name</th>
              <th style={{ padding: 8 }}>Host</th>
              <th style={{ padding: 8 }}>Score</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((n) => (
              <tr key={n.id} style={{ borderBottom: "1px solid #f3f4f6" }}>
                <td style={{ padding: 8 }}>{n.name}</td>
                <td style={{ padding: 8 }}>
                  {n.host}:{n.port}
                </td>
                <td style={{ padding: 8 }}>
                  <ScoreBadge score={n.latest_score ?? undefined} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
      <section style={{ marginTop: 32 }}>
        <h2>Health score history</h2>
        <HealthChart nodes={rows} />
      </section>
    </div>
  );
}
