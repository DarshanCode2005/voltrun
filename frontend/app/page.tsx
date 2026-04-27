export default function HomePage() {
  return (
    <div>
      <h1>voltrun</h1>
      <p>GPU preflight checks, training runs, and live dashboards.</p>
      <ul>
        <li>
          <a href="/dashboard">Dashboard</a> — nodes, health scores (SSE every 30s), charts
        </li>
        <li>
          <a href="/runs">Runs</a> — training tracker and loss curves
        </li>
      </ul>
    </div>
  );
}
