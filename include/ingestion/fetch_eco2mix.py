"""Ingestion (couche bronze) : données éCO2mix nationales de RTE (open data ODRÉ).

Télécharge la consommation et la production d'électricité en France
(pas de 15 minutes) via l'API ODRÉ, puis charge la table brute
`bronze.eco2mix` dans une base DuckDB.

Exemples :
    python include/ingestion/fetch_eco2mix.py --days 30
    python include/ingestion/fetch_eco2mix.py --from-csv tests/fixtures/eco2mix_sample.csv
"""
from __future__ import annotations

import argparse
import io
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import duckdb
import pandas as pd
import requests

API_URL = (
    "https://odre.opendatasoft.com/api/explore/v2.1/catalog/datasets/"
    "eco2mix-national-tr/exports/csv"
)

# Colonnes conservées (noms de l'API ODRÉ).
COLUMNS = [
    "date_heure", "consommation", "prevision_j1", "prevision_j",
    "fioul", "charbon", "gaz", "nucleaire", "eolien", "solaire",
    "hydraulique", "pompage", "bioenergies", "ech_physiques", "taux_co2",
]

DEFAULT_DB = Path(os.environ.get("ENERGY_DB", Path(__file__).resolve().parents[1] / "data" / "energy.duckdb"))


def fetch_from_api(days: int) -> pd.DataFrame:
    """Télécharge les `days` derniers jours depuis l'API ODRÉ (export CSV)."""
    start = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")
    params = {
        "select": ",".join(COLUMNS),
        "where": f"date_heure >= date'{start}'",
        "order_by": "date_heure",
        "timezone": "Europe/Paris",
        "delimiter": ";",
    }
    resp = requests.get(API_URL, params=params, timeout=120)
    resp.raise_for_status()
    return pd.read_csv(io.StringIO(resp.text), sep=";")


def normalize(df: pd.DataFrame) -> pd.DataFrame:
    """Garantit un schéma stable : toutes les colonnes attendues, dans l'ordre."""
    for col in COLUMNS:
        if col not in df.columns:
            df[col] = pd.NA
    df = df[COLUMNS].copy()
    df["date_heure"] = pd.to_datetime(df["date_heure"], utc=True)
    df["_ingested_at"] = pd.Timestamp.now(tz="UTC")
    return df


def load_to_duckdb(df: pd.DataFrame, db_path: Path) -> int:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(db_path)) as con:
        con.execute("CREATE SCHEMA IF NOT EXISTS bronze")
        con.register("df_src", df)
        con.execute("CREATE OR REPLACE TABLE bronze.eco2mix AS SELECT * FROM df_src")
        return con.execute("SELECT count(*) FROM bronze.eco2mix").fetchone()[0]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=30, help="Nombre de jours à télécharger")
    parser.add_argument("--from-csv", type=Path, help="Charger un CSV local au lieu de l'API")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="Chemin de la base DuckDB")
    parser.add_argument("--export-csv", type=Path, help="Exporter aussi la table brute en CSV (pour Databricks)")
    args = parser.parse_args(argv)

    raw = pd.read_csv(args.from_csv, sep=";") if args.from_csv else fetch_from_api(args.days)
    df = normalize(raw)
    if args.export_csv:
        args.export_csv.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(args.export_csv, sep=";", index=False)
    rows = load_to_duckdb(df, args.db)
    print(f"bronze.eco2mix : {rows} lignes chargées dans {args.db}")
    return rows


if __name__ == "__main__":
    main()
