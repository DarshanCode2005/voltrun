"use client";

import { useCallback, useEffect, useState } from "react";
import { browserApiBase, fetchJson } from "@/lib/api";

type Alert = {
  id: number;
  kind: string;
  title: string;
  body: string;
  created_at: string;
};

export function AlertBanner() {
  const [alerts, setAlerts] = useState<Alert[]>([]);

  const load = useCallback(async () => {
    try {
      const data = await fetchJson<Alert[]>(`/api/alerts?dismissed=false`);
      setAlerts(data);
    } catch {
      setAlerts([]);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const dismiss = async (id: number) => {
    await fetch(`${browserApiBase}/api/alerts/${id}/dismiss`, { method: "PATCH" });
    setAlerts((a) => a.filter((x) => x.id !== id));
  };

  return (
    <div id="alerts" style={{ marginBottom: alerts.length ? 16 : 0, scrollMarginTop: 12 }}>
      {alerts.map((a) => (
        <div
          key={a.id}
          style={{
            border: "1px solid #b45309",
            background: "#fff7ed",
            color: "#7c2d12",
            padding: "10px 12px",
            borderRadius: 8,
            marginBottom: 8,
            display: "flex",
            justifyContent: "space-between",
            gap: 12,
            alignItems: "flex-start",
          }}
        >
          <div>
            <strong>{a.title}</strong>
            <div style={{ marginTop: 4, fontSize: 14 }}>{a.body}</div>
          </div>
          <button
            type="button"
            onClick={() => void dismiss(a.id)}
            style={{ flexShrink: 0, cursor: "pointer" }}
          >
            Dismiss
          </button>
        </div>
      ))}
    </div>
  );
}
