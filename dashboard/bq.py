"""
Small helpers to read Imbuto marts from BigQuery into pandas DataFrames.

Uses Application Default Credentials (same as gcloud / dbt oauth).
"""

from __future__ import annotations

import os

import pandas as pd
from google.cloud import bigquery

PROJECT = os.environ.get("GCP_PROJECT_ID", "imbuto-analytics")
MARTS = os.environ.get("BQ_MARTS_DATASET", "imbuto_dev_dbt_marts")


def _client() -> bigquery.Client:
    return bigquery.Client(project=PROJECT)


def query_df(sql: str) -> pd.DataFrame:
    """Run SQL and return a DataFrame."""
    return _client().query(sql).to_dataframe(create_bqstorage_client=False)


def wholesale_daily() -> pd.DataFrame:
    sql = f"""
    select
      price_date,
      avg_price_eur_mwh,
      min_price_eur_mwh,
      max_price_eur_mwh,
      price_range_eur_mwh,
      stdev_price_eur_mwh
    from `{PROJECT}.{MARTS}.fct_wholesale_price_day`
    where market_code = 'DE-LU'
    order by price_date
    """
    return query_df(sql)


def wholesale_monthly() -> pd.DataFrame:
    sql = f"""
    select
      year_month,
      avg_price_eur_mwh,
      min_price_eur_mwh,
      max_price_eur_mwh,
      volatility_stdev_eur_mwh,
      n_days
    from `{PROJECT}.{MARTS}.fct_wholesale_price_month`
    where market_code = 'DE-LU'
    order by year_month
    """
    return query_df(sql)


def household_prices_headline() -> pd.DataFrame:
    """Default cut: band DC, all taxes, EUR."""
    sql = f"""
    select
      time_period,
      price_per_kwh,
      currency,
      consumption_band,
      tax_level
    from `{PROJECT}.{MARTS}.fct_household_electricity_price`
    where country_code = 'DE'
      and consumption_band = 'KWH2500-4999'
      and tax_level = 'I_TAX'
      and currency = 'EUR'
    order by time_period
    """
    return query_df(sql)


def poverty_headline() -> pd.DataFrame:
    """TOTAL household composition + TOTAL poverty status."""
    sql = f"""
    select
      time_period,
      indicator_code,
      indicator_name,
      share_pct
    from `{PROJECT}.{MARTS}.fct_energy_poverty_indicator`
    where country_code = 'DE'
      and household_composition = 'TOTAL'
      and poverty_status = 'TOTAL'
    order by indicator_code, time_period
    """
    return query_df(sql)
