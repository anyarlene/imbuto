# Metrics

Canonical definitions for v1. Dashboard and marts should match this file.

## Wholesale (Energy-Charts · DE-LU)

| Metric | Definition | Grain |
|--------|------------|-------|
| Day-ahead price | Spot day-ahead price from Energy-Charts, €/MWh | Interval (hour or 15-min) |
| Daily average / min / max | Aggregates of interval prices for the Berlin calendar day | Day |
| Daily range | `max − min` for the day | Day |
| Monthly average | Mean of interval prices in the month | Month |
| Monthly volatility (v1) | Standard deviation of interval prices in the month | Month |
| Expensive periods | Top-N days or months by average or max (dashboard parameter) | Day / month |

**Market:** `DE-LU` (not interchangeable with country `DE` in joins without `dim_market`).

## Household prices (Eurostat · `nrg_pc_204`)

| Metric | Default cut | Notes |
|--------|-------------|-------|
| Household electricity price | Band **DC** `KWH2500-4999`, tax **I_TAX**, currency **EUR** (also store **PPS**) | Semi-annual; € or PPS per kWh |
| Price (ex-tax variants) | Optional `X_TAX` / `X_VAT` in the fact; not default headline | For component storytelling later |

## Energy poverty / affordability (Eurostat)

| Metric | Dataset | Definition |
|--------|---------|------------|
| Inability to keep home adequately warm | `ilc_mdes01` | Share of population (EU-SILC), % |
| Arrears on utility bills | `ilc_mdes07` | Share of population (EU-SILC), % |

## v1 storytelling constraint

Germany only: show **time series** and co-movement of price vs poverty shares. Do not claim cross-country “least affordable” until peers are in the allowlist.
