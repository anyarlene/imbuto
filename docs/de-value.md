# Problems these companies face → what Imbuto’s DE work delivers

Concrete mapping for EnergyTech / ClimateTech / FinTech-style consumers. Tied to the two v1 questions only.

```mermaid
flowchart LR
  P[Sector problem] --> Q[Business question]
  Q --> S[DE solution]
  S --> C[Consumers]
```

---

## 1. Wholesale market (Germany)

| Layer | Content |
|-------|---------|
| **Problem** | Day-ahead prices are pulled ad hoc into spreadsheets; crisis spikes and quiet volatility are hard to compare consistently. |
| **Question** | How have DE day-ahead wholesale prices evolved, and when was power most expensive or most volatile? |
| **DE solution** | Scheduled Energy-Charts → bronze → tested interval/day/month wholesale facts; freshness tests; simple dashboard. |
| **Consumers** | **Procurement / risk** (exposure windows); **product / pricing** (pass-through timing); **leadership** (crisis vs normal regime). |

---

## 2. Affordability / access (Germany first)

| Layer | Content |
|-------|---------|
| **Problem** | “High price” in €/kWh is not the same as “unaffordable”; poverty indicators live in another extract and rarely sit next to price with clear definitions. |
| **Question** | How have household electricity prices and energy-poverty indicators evolved in Germany, and what does affordability look like over time? |
| **DE solution** | Eurostat-backed household price fact (fixed band/tax cuts) + poverty indicator fact (`ilc_mdes01`, `ilc_mdes07`); documented metrics; DQ on missing periods. |
| **Consumers** | **Product / market** (where pain trends); **ESG / policy**; **finance / impact**. |

Cross-country “least affordable” ranks appear when the country allowlist expands — same marts, different filter.

---

## Platform care (cross-cutting)

Trusted schedules, clear grains, tests, and an operations note so decisions are not based on silent failures — plus cost-aware GCP (Scheduler + Cloud Run Job, Terraform, budget alert).
