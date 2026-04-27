"use client";

import { useEffect, useMemo, useState } from "react";
import { AlertBanner } from "@/components/AlertBanner";
import { HealthChart, type NodeRow } from "@/components/HealthChart";
import { ScoreBadge } from "@/components/ScoreBadge";
import { browserApiBase, fetchJson } from "@/lib/api";

type NodesResponse = { nodes: NodeRow[] };

export default function DashboardPage() {
  const [nodes, setNodes] = useState<NodeRow[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const es = new EventSource(`${browserApiBase}/api/nodes/stream`);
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
  }, []);

  useEffect(() => {
    void (async () => {
      try {
        const data = await fetchJson<NodesResponse>("/api/nodes");
        setNodes(data.nodes);
      } catch (e) {
        setError(String(e));
      }
    })();
  }, []);

  const rows = useMemo(() => nodes, [nodes]);

  return (
    <div>
      <h1>Dashboard</h1>
      <p style={{ color: "#4b5563" }}>
        Live node list updates every 30s via SSE. Run checks from the API:{" "}
        <code>POST /api/nodes/check</code>.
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
