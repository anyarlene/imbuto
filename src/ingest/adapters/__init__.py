"""
Adapters = thin modules, one per external data source.

Each adapter knows how to talk to that source (URLs, license checks, etc.).
Shared “write to GCS / BigQuery” code will live outside adapters later.
"""
