# Source decisions

How Imbuto chooses upstream data for the two v1 business questions. Goal: smallest high-quality set, API-first, decision-grade grain and license.

## Chosen sources (v1)

```mermaid
flowchart TB
  Q1[Q1: DE wholesale level and volatility]
  Q2[Q2: DE household price and energy poverty]
  EC[Energy-Charts /v2/price · bzn DE-LU]
  ES1[Eurostat nrg_pc_204]
  ES2[Eurostat ilc_mdes01]
  ES3[Eurostat ilc_mdes07]
  Q1 --> EC
  Q2 --> ES1
  Q2 --> ES2
  Q2 --> ES3
```

| Need | Source | Why |
|------|--------|-----|
| Day-ahead wholesale €/MWh, DE | **Energy-Charts** `GET /v2/price?bzn=DE-LU` | Documented REST API, no key, hourly/15-min grain, **CC BY 4.0** for DE-LU (SMARD upstream), license field in v2 envelope |
| Household €/kWh (and PPS) | **Eurostat** `nrg_pc_204` | Official semi-annual prices, bands/tax/currency dims, Statistics API |
| Inability to keep home warm | **Eurostat** `ilc_mdes01` | Standard EU-SILC affordability indicator |
| Arrears on utility bills | **Eurostat** `ilc_mdes07` | Complements price with payment-stress signal |

**v1 geography:** country allowlist = `DE` only; wholesale market = bidding zone `DE-LU` (Germany–Luxembourg zone since 2018-10-01).

Config lives in [`config/sources.yaml`](../config/sources.yaml).

## Alternatives considered

| Candidate | Role | Why not primary in v1 |
|-----------|------|------------------------|
| **SMARD** (BNetzA) | Same DE market prices as Energy-Charts relays | Undocumented chart JSON; worse automation; keep as provenance / fallback |
| **ENTSO-E** Transparency | Europe-wide day-ahead | Token + email setup; day-ahead prices often **not** free to republish; XML complexity; overkill for DE-only |
| **Ember** wholesale CSVs | Cleaned multi-country wholesale | Overlaps Q1; gap interpolation weakens strict volatility DQ; no household/poverty for Q2 |
| **EPAH** dashboard | Energy-poverty framing | UI over Eurostat — cite in narrative, do not ingest as a pipeline source |

## Selection criteria (priority order)

1. Fit to the two business questions (grain, history, license, metrics)  
2. API or stable automated download over scraping  
3. Reliability, refresh, auth, rate limits, cost on GCP trial  
4. Smallest set that still covers both questions well  
5. Nice-to-have only: later multi-country potential — never reject a better Europe source for lacking Africa coverage  

## Operational notes

- **Energy-Charts:** ~2 requests/minute on `/price`; backfill must chunk and honour `429` / `Retry-After`. Reject or fail the run if response license is not CC BY 4.0 for stored/public use.  
- **Eurostat:** filter by allowlist `geo`; prefer weekly refresh (source is semi-annual / annual).  
- **History:** DE-LU series effectively from **2018-10-01** (zone split). Enough for crisis vs recent regimes.

## Extending beyond Germany later

Add ISO codes to the allowlist; keep fact/dim names country-agnostic. New regions (e.g. Kenya) get a **new adapter** when Eurostat/Energy-Charts do not apply — not a v1 requirement.

## Attribution

Published dashboards and READMEs must attribute Energy-Charts / Bundesnetzagentur SMARD (CC BY 4.0) and Eurostat as required by their terms.
