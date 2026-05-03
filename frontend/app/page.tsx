const apiBase = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function HomePage() {
  return (
    <div className="home-wrap">
      <header className="home-hero">
        <p className="home-kicker">Traceable post-training</p>
        <h1 style={{ fontSize: "2rem", margin: "0 0 12px", letterSpacing: "-0.02em" }}>voltrun</h1>
        <p className="home-tagline">
          Every model output traces back to the exact <em>dataset version</em>, <em>run</em>, and{" "}
          <em>GPU</em> it came from. Reproducible by construction. Reliability built in.
        </p>
      </header>

      <section className="home-section" aria-labelledby="why-heading">
        <h2 id="why-heading">Why this product exists</h2>
        <ul className="home-list">
          <li>
            Teams shipping fine-tunes manage <strong>evolving datasets, runs, and feedback loops</strong>{" "}
            — but their tools treat each as a separate silo. When a model says something bad, no
            one can answer <em>&quot;why did it say this?&quot;</em> without forensics.
          </li>
          <li>
            Voltrun gives that loop a control plane: Git-style versioning for datasets, every
            training run pinned to a <code>dataset_version</code>, and one-click lineage from an
            output back to the samples that produced it.
          </li>
          <li>
            On top of that, GPU health and run cost stay in the same surface — so the same product
            that explains a bad answer also catches a broken node before the budget burns.
          </li>
        </ul>
      </section>

      <section className="home-section" aria-labelledby="today-heading">
        <h2 id="today-heading">What Voltrun does today</h2>
        <ul className="home-list">
          <li>
            <strong>Dataset versioning</strong> — immutable commits, content hashes, and a visual
            diff so &quot;what changed between v12 and v13&quot; is a screen, not a Jira thread.
            See <a href="/datasets">/datasets</a>.
          </li>
          <li>
            <strong>Output → Data lineage</strong> — paste a model output, get the top-K training
            samples by TF-IDF similarity, with a clear caveat: this is a transparent proxy for
            influence, not gradient-based attribution. See <a href="/lineage">/lineage</a>.
          </li>
          <li>
            <strong>Eval Compare</strong> — Model A vs Model B with metric deltas
            (truthfulness, verbosity, hallucination_rate). See{" "}
            <a href="/runs">/runs</a> → pick a run → Compare.
          </li>
          <li>
            <strong>GPU reliability layer</strong> — node scores, history, stalled-loss alerts.
            See <a href="/dashboard">/dashboard</a>.
          </li>
        </ul>
      </section>

      <section className="home-section" aria-labelledby="ladder-heading">
        <h2 id="ladder-heading">Honest scope ladder</h2>
        <ul className="home-list">
          <li>
            <strong>v0 (today):</strong> dataset versioning + diff, lineage via TF-IDF
            nearest-neighbors, run-to-version FK, basic eval compare, GPU reliability.
          </li>
          <li>
            <strong>v1 (next):</strong> pgvector + sentence-transformer embeddings, search-first
            sample filters, run preset templates (SFT / DPO recipes).
          </li>
          <li>
            <strong>v2:</strong> influence-based attribution, synthetic-data tagging, training
            orchestrator hooks (HF Trainer / Axolotl callbacks).
          </li>
        </ul>
      </section>

      <section className="home-section">
        <div className="home-cta-row">
          <a
            href="/datasets"
            style={{
              display: "inline-block",
              padding: "10px 18px",
              background: "#111827",
              color: "#f9fafb",
              borderRadius: 8,
              fontWeight: 600,
              textDecoration: "none",
            }}
          >
            Datasets
          </a>
          <a
            href="/lineage"
            style={{
              display: "inline-block",
              padding: "10px 18px",
              background: "#111827",
              color: "#f9fafb",
              borderRadius: 8,
              fontWeight: 600,
              textDecoration: "none",
            }}
          >
            Lineage
          </a>
          <a
            href="/runs"
            style={{
              display: "inline-block",
              padding: "10px 18px",
              background: "#e5e7eb",
              color: "#111827",
              borderRadius: 8,
              fontWeight: 600,
              textDecoration: "none",
            }}
          >
            Runs
          </a>
          <a
            href="/dashboard"
            style={{
              display: "inline-block",
              padding: "10px 18px",
              background: "#e5e7eb",
              color: "#111827",
              borderRadius: 8,
              fontWeight: 600,
              textDecoration: "none",
            }}
          >
            Dashboard
          </a>
          <a href={`${apiBase}/docs`} style={{ color: "#2563eb" }}>
            API docs
          </a>
        </div>
        <p className="home-footnote">
          Real GPU on this machine: <code>./scripts/push-local-gpu.sh</code> (see README).
        </p>
      </section>
    </div>
  );
}
