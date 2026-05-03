# LLM Training Platform Prototype Playbook

## 1) Vision and Problem Statement

### Core pain
Teams training or fine-tuning LLMs waste time on infrastructure and reliability instead of model quality:
- Broken SDKs and flaky integrations
- GPU instances that fail after startup delay
- Weak observability during training
- Fragmented dataset workflows (ingest, versioning, quality, lineage)
- Manual cost tracking and incident response

### Product vision
Build a **Training Reliability + Dataset Ops platform** for small to mid-size AI teams doing post-training/specialization, so they can go from idea to a stable run quickly.

A good wedge is not "train foundation models from scratch," but:
- Fine-tuning / adapter training
- Evaluation and iterative post-training
- Small-to-medium data pipelines
- Multi-cloud / bring-your-own GPU environments

---

## 2) Ideal Customer Profile (ICP) and Beachhead

### ICP (first 12 months)
- 2-20 person AI startups
- Applied AI teams inside SaaS companies
- Labs running daily/weekly fine-tunes, not hyperscale pretraining
- Team pain threshold: spending 10+ engineer-hours/week on infra/debugging

### Buyer persona
- Technical founder, Head of AI, ML Platform Lead
- Wants fewer failed runs and less ops toil
- Can approve $500-$5,000/month quickly if ROI is clear

### Best first verticals
1. Customer support/copilot startups
2. Healthcare/legal/finance LLM vertical apps (need data control + audit)
3. Agencies building custom LLMs for clients

---

## 3) Product Positioning and Category

### Positioning statement
"We make LLM fine-tuning reliable: preflight every GPU, run tracking with live debugging, and dataset lineage in one place."

### Category strategy
Position as **"LLM Training Reliability Platform"** (not generic MLOps). Reliability is urgent and easy to quantify:
- failed-run rate
- mean time to detection
- cost wasted on failed runs

---

## 4) Prototype Scope (what to build first)

You already have a strong base in `voltrun` (GPU checks, run tracking, alerts). Extend it into a demo that proves business value in 1-2 weeks.

## Phase 1 (current + immediate)
- GPU preflight health checker
- Run tracker + loss chart
- Basic alerting
- Dashboard + score history

## Phase 2 (must-have to sell pilots)
1. **Job launcher + templates**
   - Start jobs from reusable recipes (LoRA, SFT, DPO)
   - Store launch config and env snapshot
2. **Dataset registry (lightweight)**
   - Dataset entries: source, schema, row count, quality score, owner, tags
   - Dataset versions and run-to-dataset linkage
3. **Failure forensics**
   - Capture stderr/stdout, OOM/restart events, host metadata
   - Root-cause summaries
4. **Cost governance**
   - Per-run and per-project cost burn, budget thresholds

## Phase 3 (sticky differentiators)
1. **Automated triage agents**
   - Detect common failure patterns and propose fixes
2. **Experiment compare view**
   - Hyperparams, metrics, cost, and dataset deltas side by side
3. **Cluster abstraction**
   - Unified control plane across local + cloud + rented clusters
4. **Reproducibility bundles**
   - One-click export: code commit, env, dataset version, run config, artifacts

---

## 5) Feature Blueprint for Early Customers

## A. Reliability layer (highest value)
- Node preflight before scheduling
- Continuous node scoring
- Auto-quarantine bad nodes
- Training guardrails (loss explosion, NaNs, no-improvement windows)
- Incident feed + Slack/Teams alerts

## B. Training experience
- Standardized run specs
- Checkpoint visibility
- Loss/throughput/VRAM/time-to-completion charts
- Resume/retry semantics

## C. Dataset operations (simple but credible)
- Register dataset metadata
- Version datasets with immutable IDs
- Track transformations and quality checks
- Tie each run to exact dataset version

## D. Team workflows
- Shared dashboards
- Run ownership and notes
- Postmortem templates
- Role-based access (basic)

---

## 6) Technical Architecture (prototype to v1)

## Control plane
- FastAPI backend (already in place)
- Postgres for metadata/state
- Background workers for checks/alerts/schedulers
- SSE/WebSocket for live updates

## Data plane
- GPU nodes accessed via SSH agent or local collector
- Training adapters for PyTorch, HF Trainer, Axolotl, etc.
- Optional object storage integration for artifacts/checkpoints

## Observability
- Structured event stream
- Run events table
- Metrics collection (GPU util, VRAM, step time, tokens/sec)

## Security
- Key management (no plaintext key storage)
- Secrets from env/vault
- Tenant/project isolation

---

## 7) 90-Day Execution Plan

## Days 1-30: Build sellable MVP
- Harden node checks + run ingest
- Add dataset registry basics
- Add job templates
- Add project/workspace concept
- Produce polished demo script and screenshots

## Days 31-60: Pilot readiness
- Add run logs and failure forensics
- Add budget alerts + cost dashboard
- Add basic RBAC
- Onboard 3-5 design partners manually

## Days 61-90: Convert to paid pilots
- Weekly reliability report per pilot
- Improve onboarding speed to <1 day
- Add billing and usage metering
- Convert 2-3 pilots to paid plans

---

## 8) Early Customer Acquisition Strategy

## A. Design-partner funnel
Target 30-50 teams; close 5 design partners.

Outreach hook:
"We'll cut failed training runs by 30-50% in 30 days or you don't pay for pilot."

## B. Founder-led channels
- Direct outreach to AI founders/ML leads on LinkedIn/X
- Post technical teardown content:
  - "Why your LLM run failed after 40 minutes"
  - "GPU preflight checklist that saves $$$"
- Offer free training reliability audit calls

## C. Community strategy
- Open-source one non-core component (e.g., preflight checks client)
- Use OSS as lead magnet to paid hosted platform

## D. Sales motion
- Start with founder-led sales
- 2-week pilot with clear success metrics
- Convert with annual discount after proof

---

## 9) Pricing Model (initial)

### Option A: Hybrid SaaS + usage
- Platform fee: $299-$1,499/month by team size
- Usage: per active GPU-hour monitored or per run

### Option B: Reliability ROI pricing
- Base fee + success fee on cost saved from avoided failed runs

### Early recommendation
Start simple:
- Starter: $299/month (up to N runs)
- Growth: $999/month (team features + alerts + dataset registry)
- Pilot/Enterprise: custom

---

## 10) Success Metrics to Track

## Product metrics
- Weekly active projects
- Runs created per team
- % runs with complete lineage (data + config + artifacts)

## Reliability metrics
- Failed run rate
- Mean time to detect issues
- Wasted GPU-hours avoided

## Business metrics
- Pilot-to-paid conversion
- Net revenue retention (later)
- Gross margin on hosted workloads

---

## 11) Competitive Landscape

## Direct/adjacent competitors
- Weights & Biases (experiment tracking + MLOps)
- Comet ML, Neptune (tracking + observability)
- Baseten, Replicate, Modal, RunPod (inference/training workflows in parts)
- ClearML, Kubeflow, MLflow ecosystems
- Cloud-native stacks (SageMaker, Vertex AI, Azure ML)

## What many current solutions still lack (for your wedge)
1. **Training reliability-first UX**
   - Most tools are tracking-first, not preflight/failure-prevention-first
2. **Opinionated post-training workflows**
   - Lots of flexibility, little guided path for fine-tune loops
3. **Unified data+run+infra lineage for small teams**
   - Usually spread across multiple tools
4. **Fast troubleshooting loop**
   - Alerts exist, but actionable fix recommendations are weak

Your advantage can be: **"We prevent failures before they burn time and money."**

---

## 12) Risks and Mitigations

## Risk: crowded market
Mitigation: narrow wedge (LLM training reliability) + strong ROI proof.

## Risk: infrastructure-heavy product
Mitigation: avoid owning full compute early; focus on orchestration/reliability layer.

## Risk: long enterprise sales cycles
Mitigation: win startups first with low-friction pilot pricing.

## Risk: feature sprawl
Mitigation: enforce roadmap sequence (Reliability -> Dataset basics -> Collaboration).

---

## 13) Should You Continue Building This?

### Short answer
**Yes, if you stay focused on a sharp wedge and ship with customers every week.**

This is a strong founder-market-fit idea because:
- You have lived pain and credibility
- Problem is frequent and expensive
- Buyers feel pain immediately

### Conditions for "yes"
Continue if within 6-10 weeks you can show:
- 3+ design partners actively using it
- Measurable reduction in failed/wasted runs
- At least 1-2 willing to pay

If not, narrow further (e.g., "GPU preflight + failed-run prevention only") before expanding.

---

## 14) Earnings Potential (realistic ranges)

These are directional estimates, not guarantees.

## 12-18 months (focused execution)
- 20-50 paying teams
- ARPA: $300-$1,500/month
- ARR rough range: **$72k-$900k**

## 24-36 months (good product-market fit)
- 100-300 paying teams
- ARPA: $800-$3,000/month (mix of startup + growth accounts)
- ARR rough range: **$960k-$10M+**

Upside improves significantly if you win mid-market accounts with strong reliability ROI and become part of their default training stack.

---

## 15) Next 14-Day Action Checklist

1. Productize your current prototype into a clean hosted demo
2. Add dataset registry v1 + run linkage
3. Add failure forensics panel and run-level logs
4. Create a "training reliability audit" landing page
5. Outreach to 30 target teams with tailored messages
6. Run 10 discovery calls, close 3 design partners
7. Define pilot success metrics before implementation
8. Publish 2 deep technical posts demonstrating failures you prevent

---

## 16) Messaging You Can Reuse

### One-liner
"Voltrun helps AI teams run reliable LLM fine-tuning by catching bad GPUs, tracking every run, and preventing expensive training failures."

### Pitch
"Most teams still lose hours debugging broken nodes and failed runs. Voltrun adds a reliability control layer for LLM training: preflight checks, live run diagnostics, cost/risk alerts, and reproducible run history. We help teams ship model improvements faster with less GPU waste."

---

## 17) Vizuara Residency (Cohort 01) — Application Strategy & How Much to Build

This section aligns the playbook with **Vizuara Residency**: *you bring the idea*, *16 weeks to paying users*, *proactive builders who ship without being asked*. Selection is **output-weighted**, not résumé-weighted.

### 17.1 What they are actually selecting for

From the program framing, strong applicants typically show:

| Signal | Why it matters |
|--------|----------------|
| **Working product surface** | Not slides — something runnable (even if ugly). |
| **Velocity** | Evidence you ship weekly: commits, releases, users trying builds. |
| **Clarity of wedge** | One painful problem, one ICP — not “platform for everything.” |
| **Monetization path** | How you get to **first revenue by week 12** inside their arc. |
| **Agency** | You debug at 2am *because you want to* — show initiative (docs, demos, outreach). |

**Important:** “Vercel for LLMOps / training / MLOps” is a **10-year north-star narrative**. For selection and for weeks 1–4, you win with a **sharp wedge** that maps to *today’s* buyer pain, then expand.

**Recommended public one-liner for the application:**  
*“Voltrun is the reliability control plane for LLM fine-tuning: preflight GPUs, track every run, alert before money burns — the layer teams need before they trust training infra.”*  
(Internally, your vision can still be “Vercel for LLMOps”; externally, **reliability + run ops** is easier to believe in 16 weeks.)

### 17.2 How much to build *before* you apply (minimum credible package)

Aim for **one vertical slice** that a stranger can use in **under 10 minutes**. Quantitatively, target:

| Deliverable | “Enough” bar |
|-------------|----------------|
| **Hosted or one-command demo** | URL or `docker compose up` + README; no “email me for access” unless unavoidable. |
| **Core loop closed** | Register asset → run check / start run → see live status → history → alert or cost signal. |
| **3–5 real conversations** | Notes from ML founders or platform leads (even informal) on *failed runs / bad GPUs*. |
| **10+ meaningful commits** in last 2–4 weeks | Shows momentum; empty GitHub hurts. |
| **90–120s screen recording** | Walkthrough: problem → your product → outcome. |
| **1-page PDF or Notion** | Problem, wedge, ICP, 16-week plan, ask (design partners). |

**Optional but strong differentiator:** LOI, pilot agreement, or **first dollars** (even small) — Vizuara explicitly calls out revenue as a bonus.

You **do not** need: multi-tenant billing, full Kubernetes scheduler, or “every cloud” — those come *after* you’re in the room.

### 17.3 Exact scope: what to build in a new doc section (for your application narrative)

Map your build to **their 16-week arc** so reviewers see you already think in *ship → revenue* terms.

#### Weeks 1–4 (align with “Sharpen the idea” — you should partly *pre-complete* this before Day 1)

**Build (concrete):**

1. **Product rename / positioning clarity** — One product name (e.g. Voltrun), one wedge sentence, one ICP (e.g. “2–20 person teams fine-tuning LLMs weekly”).
2. **Reliability MVP (you have a head start)**  
   - GPU / node health → **score + history** (done in prototype).  
   - **Local ingest path** so laptop demos work without SSH (done).  
   - **Streaming samples** under load (optional demo polish).
3. **Run tracker MVP**  
   - Create run, patch metrics, loss curve, **estimated cost** tied to node rate (done).  
   - Add **run status + failure reason** field (even if manual at first).
4. **One “aha” differentiator**  
   - Example: **preflight gate** — “don’t start training until node score ≥ X” (rule + UI toggle).  
   - Or: **postmortem export** — one JSON bundle: node report + run config + last metrics.

**Proof for application:** 5 external users or teams *tried* the demo (doesn’t have to be production).

#### Weeks 5–12 (their “Ship every week” — your application should *promise* this roadmap credibly)

**Build (concrete milestones, one release theme per week):**

| Week theme | Ship |
|------------|------|
| Dataset registry v0 | CRUD datasets, link `run → dataset_version_id` |
| Job template v0 | One YAML/JSON “recipe” for a standard fine-tune (even if job is stubbed) |
| Logs / forensics v0 | Store last N KB of logs per run; surface in UI |
| Auth + projects | Simple API keys or login; isolate runs by `project_id` |
| Hosted deploy | One production URL (e.g. VPS + Docker or managed Postgres) |
| Billing hook | Stripe *test* mode or “Contact for pilot” with **priced** pilot tier |

**Revenue milestone they care about:** by week 12, **real money or signed pilot** — your application should name *who* is closest to paying and *what* they pay for (e.g. “$499/mo for 3 seats + N runs monitored”).

#### Weeks 13–16 (“Monetize and scale”)

- Case study from 1–2 pilots (before/after failed-run time or GPU waste).  
- Demo Day narrative: **metric + quote + roadmap** to “Vercel for LLMOps” (control plane, templates, edge deploy — *staged*, not day-1).

### 17.4 “Vercel for LLMOps” — honest scope ladder (don’t over-promise in the application)

Use this ladder in written materials so you sound ambitious *and* grounded:

| Stage | What “Vercel-like” means here | Timeline hint |
|-----|------------------------------|----------------|
| **v0** | One-command deploy *of the control plane*; great DX for *your* product | Now–4 weeks |
| **v1** | `voltrun push` / CLI: register node, start check, stream run metrics | Residency weeks 5–8 |
| **v2** | Git-connected training: commit → reproducible run spec → artifact | Residency weeks 9–12 |
| **v3** | Multi-environment runners (SSH, k8s, cloud API) behind one abstraction | Post–16 weeks or stretch |

### 17.5 Application checklist (copy-paste)

- [ ] Live demo link + `README` with 5-minute setup  
- [ ] 90–120s Loom: problem → demo → who pays  
- [ ] GitHub: recent activity, clear `CONTRIBUTING` or roadmap  
- [ ] 1-page: ICP, wedge, competitor gap, 16-week plan, revenue hypothesis  
- [ ] Evidence: 3–5 user conversations (summaries)  
- [ ] Stretch: pilot LOI, waitlist count, or first payment  

### 17.6 How this doc section helps your odds

Reviewers are looking for **founders who don’t need to be pivoted** and who will **ship weekly**. This section gives you:

- A **minimum bar** (“enough before apply”) so you don’t under-ship.  
- A **maximum guardrail** so you don’t promise a full hyperscaler platform in 16 weeks.  
- Language that matches **their program structure** (weeks 1–4 / 5–12 / 13–16) and **their values** (proactive, shipping, monetization).

### 17.7 After you’re selected — use residency perks deliberately

- **Mentorship:** Bring *one* metric weekly (e.g. % failed runs prevented, hours saved, $ GPU waste avoided).  
- **Distribution:** Turn a technical post + short video into learner-facing content (their 14K + 199K channels are leverage if you have a clear teachable hook).  
- **Credits:** Spend Claude/GPU on *shipping the wedge*, not on exploratory refactors with no user visible output.

---

## 18) Appendix — “North star: Vercel for LLMOps” (vision paragraph for long-form applications)

You can paste this at the end of written applications as a **vision appendix** (after the wedge is clear):

*Today, teams cobble together notebooks, cloud consoles, experiment trackers, and ad-hoc scripts. Voltrun’s north star is a **developer-first control plane**: connect your compute, define your training jobs as versioned specs, deploy and observe runs with the same ergonomics developers expect from modern platforms — git-native workflows, instant previews of health and cost, and guardrails that stop bad hardware and bad runs before they burn the budget. The first wedge is **training reliability and run intelligence** for LLM fine-tuning; the platform expands into full LLMOps as teams standardize on the control plane.*

---

## 19) Reframe — “Traceable post-training” umbrella and the post-training component map

The original positioning ("LLM Training Reliability Platform") still describes what we **catch** — broken GPUs, stalled runs, blown budgets. But reviewers respond more strongly to what we **enable**: every model output traceable back to the exact dataset version, run, and GPU it came from. This section maps the six post-training components onto an honest v0 / v1 / v2 ladder so the application narrative stays ambitious *and* grounded.

### 19.1 The component map

| # | Component | v0 (in this prototype) | v1 (residency weeks 5–12) | v2 (post-residency / stretch) |
|---|-----------|------------------------|---------------------------|-------------------------------|
| 1 | **Dataset Versioning Engine** | Immutable `dataset_versions` with content hash; commit + diff (added / modified / removed); UI at `/datasets`. | Branch / merge support, sample-level provenance tags, parent-merge resolution UI. | Multi-tenant, S3-backed dataset blobs, parquet ingest, schema validation. |
| 2 | **Training Orchestrator** | `Run` model captures method (SFT/DPO), dataset_version_id, hyperparams, GPU node, loss curve. *Stubbed*: no actual training submission. | One YAML/JSON recipe → kicked off into HF Trainer / Axolotl with a callback that PATCHes metrics. | Multi-environment runners (SSH, k8s, cloud APIs) behind one abstraction. |
| 3 | **Output → Data Lineage** | TF-IDF cosine top-K over the run's `dataset_version`; method tagged `tfidf_neighbors`. | pgvector + sentence-transformer embeddings, side-by-side similarity heatmap. | Influence functions / TracIn-style attribution, gradient checkpoints. |
| 4 | **Evaluation Engine** | `evaluations` + `eval_results` linked to `eval_dataset_version_id`; `/runs/compare` returns metric deltas with direction-aware colouring. | Eval suite registry, per-sample drill-down, test-set leakage warnings. | Non-gameable evals via held-out generators, human-in-the-loop scoring. |
| 5 | **Synthetic Data Control Layer** | `dataset_samples.source` flag (`human` / `synthetic` / `unknown`) plumbed through ingest and visible in the sample UI. | Generation lineage (which model produced which row, with prompt hash); recursion guards. | Quality classifiers, automatic filtering thresholds. |
| 6 | **Search-first dataset interface** | `?q=` substring + source/tag filters on the sample table. | pgvector-backed semantic search with weighting (Typesense-style relevance); saved filter chips. | "Show me toxic examples", "show me math failures" auto-categorized via small classifier. |

### 19.2 Demo path that maps to the components (90–120s)

1. Home → tagline (Component 0: positioning).
2. `/datasets` → version list (Component 1).
3. Diff v12 → v13 (Component 1).
4. `/lineage` with sample bad output (Component 3).
5. `/runs/compare` (Component 4).
6. `/dashboard` (reliability close).

Components 2, 5, 6 are referenced in the product but not the demo's headline beats. That is intentional and we say so out loud.

### 19.3 What we explicitly do **not** ship in v0

- Real training submission (so we never overclaim being a competitor to Modal / RunPod).
- Influence-function attribution (we use TF-IDF and label it that way).
- Multi-tenant auth / billing / RBAC (single-tenant, single-project for now).
- Synthetic-data quality classifier (we surface the `source` flag without judging it).

This list is itself a selection signal: "founder who knows what to leave out."

