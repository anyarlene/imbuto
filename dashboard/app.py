"""
Imbuto Streamlit dashboard — answers the two v1 business questions from dbt marts.

Run from repo root:
  make dashboard
"""

from __future__ import annotations

import streamlit as st

# Streamlit adds this file's folder to sys.path → import sibling module `bq`
from bq import (  # type: ignore[import-not-found]
    household_prices_headline,
    poverty_headline,
    wholesale_daily,
    wholesale_monthly,
)

st.set_page_config(
    page_title="Imbuto — Electricity price & affordability",
    layout="wide",
)

st.title("Imbuto")
st.caption("Electricity price & affordability analytics · Germany v1")

st.markdown(
    """
**Data attribution:** Energy-Charts / Bundesnetzagentur SMARD (CC BY 4.0) · Eurostat.
"""
)

tab_q1, tab_q2 = st.tabs(
    [
        "Q1 · Wholesale (DE-LU)",
        "Q2 · Affordability (DE)",
    ]
)

with tab_q1:
    st.subheader("How have day-ahead wholesale prices evolved?")
    st.write(
        "Market **DE-LU**. Daily average / range and monthly volatility from "
        "`fct_wholesale_price_day` / `_month`."
    )
    try:
        daily = wholesale_daily()
        monthly = wholesale_monthly()
    except Exception as exc:  # noqa: BLE001 — show friendly error in UI
        st.error(f"Could not load wholesale marts: {exc}")
        st.stop()

    if daily.empty:
        st.warning("No wholesale daily rows yet. Run ingest + sync-gcp + dbt-build.")
    else:
        c1, c2, c3 = st.columns(3)
        c1.metric("Days covered", f"{len(daily):,}")
        c2.metric("Highest daily avg €/MWh", f"{daily['avg_price_eur_mwh'].max():.1f}")
        expensive = daily.loc[daily["avg_price_eur_mwh"].idxmax()]
        c3.metric("Most expensive day", str(expensive["price_date"])[:10])

        st.markdown("#### Daily average price")
        chart_daily = daily.set_index("price_date")[["avg_price_eur_mwh"]]
        st.line_chart(chart_daily)

        st.markdown("#### Daily price range (max − min)")
        st.bar_chart(daily.set_index("price_date")[["price_range_eur_mwh"]])

        st.markdown("#### Top expensive days (by average)")
        st.dataframe(
            daily.nlargest(10, "avg_price_eur_mwh")[
                ["price_date", "avg_price_eur_mwh", "min_price_eur_mwh", "max_price_eur_mwh"]
            ],
            use_container_width=True,
        )

    if not monthly.empty:
        st.markdown("#### Monthly average & volatility (stdev of intervals)")
        st.dataframe(monthly, use_container_width=True)
        st.bar_chart(monthly.set_index("year_month")[["volatility_stdev_eur_mwh"]])

with tab_q2:
    st.subheader("How have household prices and energy-poverty indicators evolved?")
    st.write(
        "Headline cuts: household band **DC** (2500–4999 kWh), **I_TAX**, **EUR**; "
        "poverty indicators with **TOTAL** household / poverty status."
    )
    try:
        hh = household_prices_headline()
        pov = poverty_headline()
    except Exception as exc:  # noqa: BLE001
        st.error(f"Could not load affordability marts: {exc}")
        st.stop()

    left, right = st.columns(2)
    with left:
        st.markdown("#### Household electricity price (€/kWh)")
        if hh.empty:
            st.warning("No household price rows for the headline cut.")
        else:
            st.line_chart(hh.set_index("time_period")[["price_per_kwh"]])
            st.dataframe(hh.tail(12), use_container_width=True)

    with right:
        st.markdown("#### Energy-poverty shares (%)")
        if pov.empty:
            st.warning("No poverty indicator rows for the headline cut.")
        else:
            for code, label in [
                ("ilc_mdes01", "Unable to keep home warm"),
                ("ilc_mdes07", "Utility bill arrears"),
            ]:
                subset = pov[pov["indicator_code"] == code]
                if subset.empty:
                    continue
                st.caption(label)
                st.line_chart(subset.set_index("time_period")[["share_pct"]])
