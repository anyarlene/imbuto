# Architecture decisions

Short records of important choices: **what**, **not what**, **why**. Edit this file when a decision changes.

---

## ADR-001 — Modelling: Kimball star (not OBT-only, Vault, or Inmon 3NF)

**Status:** Accepted · **Date:** 2026-12-18

**Context:** Two questions at different grains (interval wholesale vs semester/year socio-energy stats).

**Decision:** Kimball-style stars with **separate facts per grain** and conformed country/market/date dims.

**Rejected:**

| Alternative | Why not for v1 |
|-------------|----------------|
| One big table (OBT) only | Mixes incompatible grains; invites wrong averages |
| Data Vault | Hub/sat overhead without many sources or heavy audit mandate |
| Inmon 3NF EDW | Slow time-to-mart for portfolio + trial scope |

**Consequences:** Analysts get clear marts; dbt tests attach to real PKs; extending countries is filter/config, not new fact naming.

---

## ADR-002 — Orchestration: Scheduler + Cloud Run Job (not Composer)

**Status:** Accepted · **Date:** 2026-12-18

**Context:** Need scheduled ingest on a GCP free-trial budget.

**Decision:** Cloud Scheduler triggers a Cloud Run Job container that runs ingest (and later optional dbt steps), then exits.

**How this differs from Composer:**

```mermaid
flowchart LR
  subgraph cheap [Scheduler + Cloud Run Job]
    A[Cron alarm] --> B[Start container]
    B --> C[Work]
    C --> D[Stop / pay for minutes]
  end
  subgraph heavy [Cloud Composer]
    E[Always-on Airflow]
    E --> F[Many DAGs / rich UI]
  end
```

| | Scheduler + Cloud Run Job | Cloud Composer |
|--|---------------------------|----------------|
| Model | Alarm clock + one-shot container | Always-on Airflow control plane |
| Cost | Pay per run | Continuous cluster cost |
| Best for | Few clear schedules | Complex multi-DAG estates |

**Rejected:** Composer, always-on VMs, Dataproc/Spark for v1.

**Consequences:** Simple ops story; upgrade path to Composer only if DAG complexity demands it.

---

## ADR-003 — Wholesale source: Energy-Charts v2 DE-LU

**Status:** Accepted · **Date:** 2026-12-18

**Decision:** Primary wholesale ingest via Energy-Charts `/v2/price` for `DE-LU`; require CC BY 4.0 in the license field before trusting stored public outputs.

**Rejected as primary:** SMARD-first (same signal, weaker DX), ENTSO-E (license/auth weight), Ember (overlap + interpolation).

**Details:** [sources.md](sources.md)

---

## ADR-004 — Affordability source: Eurostat trio

**Status:** Accepted · **Date:** 2026-12-18

**Decision:** `nrg_pc_204` + `ilc_mdes01` + `ilc_mdes07`; v1 geo allowlist = `DE` only.

**Rejected:** EPAH as a pipeline source; multi-country dashboard ranks in v1.

---

## ADR-005 — Terraform: professional thin slice, env via tfvars

**Status:** Accepted · **Date:** 2026-12-18

**Decision:** Minimal but production-shaped Terraform under **`infra/`** (remote state, least-privilege SA, private GCS, Scheduler OIDC, budget alert) with `dev` now and `prd.tfvars` stub for later.

**Rejected:** GKE, Shared VPC, Composer modules, multi-region DR in v1.
