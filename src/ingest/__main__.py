"""Allows: python -m ingest … (same as the imbuto-ingest console script)."""

from ingest.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
