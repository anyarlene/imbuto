"""
Imbuto Streamlit dashboard (scaffold placeholder).

Streamlit turns this Python file into a small web app. Later we will query
BigQuery marts and plot wholesale prices + affordability indicators.
"""

import streamlit as st

# Browser tab title and wide layout for charts later
st.set_page_config(
    page_title="Imbuto — Electricity price & affordability",
    layout="wide",
)

st.title("Imbuto")
st.caption("Electricity price & affordability analytics")

st.markdown(
    """
### v1 questions
1. **Wholesale (Germany):** day-ahead price level, expensive periods, volatility (`DE-LU`).
2. **Affordability (Germany):** household prices + energy-poverty indicators over time.

Charts will read dbt marts once ingest and transforms are live.
"""
)

st.info("Scaffold only — wire BigQuery marts in a later step.")
