"use client";

import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

export type NodeRow = {
  id: number;
  name: string;
  host: string;
  port: number;
  latest_score?: number | null;
  history: { checked_at: string; score: number }[];
};

function mergeSeries(nodes: NodeRow[]) {
  const byTime: Record<string, Record<string, string | number | null>> = {};
  for (const n of nodes) {
    const key = `n${n.id}`;
    for (const h of n.history) {
      const t = h.checked_at;
      if (!byTime[t]) byTime[t] = { t };
      byTime[t][key] = h.score;
    }
  }
  return Object.values(byTime).sort(
    (a, b) => new Date(String(a.t)).getTime() - new Date(String(b.t)).getTime()
  );
}

export function HealthChart({ nodes }: { nodes: NodeRow[] }) {
  const data = mergeSeries(nodes);
  if (!data.length) {
    return <p style={{ color: "#6b7280" }}>No health history yet. Run POST /api/nodes/check.</p>;
  }
  const colors = ["#2563eb", "#16a34a", "#ca8a04", "#9333ea", "#dc2626"];
  return (
    <div style={{ width: "100%", height: 320 }}>
      <ResponsiveContainer>
        <LineChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="t" tick={{ fontSize: 10 }} minTickGap={24} />
          <YAxis domain={[0, 100]} />
          <Tooltip />
          <Legend />
          {nodes.map((n, i) => (
            <Line
              key={n.id}
              type="monotone"
              dataKey={`n${n.id}`}
              name={n.name}
              stroke={colors[i % colors.length]}
              dot={false}
              connectNulls
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
