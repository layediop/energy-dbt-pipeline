"""Tests de bout en bout : ingestion -> dbt build -> vérification des tables gold."""
import sys
from pathlib import Path

import duckdb
import pandas as pd
import pytest
from dbt.cli.main import dbtRunner

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "include" / "ingestion"))
from fetch_eco2mix import COLUMNS, load_to_duckdb, normalize  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "eco2mix_sample_synthetique.csv"
DBT_DIR = ROOT / "include" / "energy_dbt"


def test_normalize_ajoute_les_colonnes_manquantes():
    df = normalize(pd.DataFrame({"date_heure": ["2026-11-01T00:00:00+01:00"], "consommation": [50000]}))
    assert list(df.columns) == COLUMNS + ["_ingested_at"]
    assert df["nucleaire"].isna().all()


@pytest.fixture(scope="module")
def db(tmp_path_factory, monkeypatch_module):
    path = tmp_path_factory.mktemp("data") / "energy.duckdb"
    load_to_duckdb(normalize(pd.read_csv(FIXTURE, sep=";")), path)
    monkeypatch_module.setenv("ENERGY_DB", str(path))
    res = dbtRunner().invoke(["build", "--project-dir", str(DBT_DIR), "--profiles-dir", str(DBT_DIR)])
    assert res.success, "dbt build a échoué"
    return path


@pytest.fixture(scope="module")
def monkeypatch_module():
    mp = pytest.MonkeyPatch()
    yield mp
    mp.undo()


def test_silver_sans_doublons_ni_nulls(db):
    with duckdb.connect(str(db)) as con:
        total, distinct = con.execute(
            "select count(*), count(distinct horodatage_utc) from silver.stg_eco2mix"
        ).fetchone()
        nulls = con.execute("select count(*) from silver.stg_eco2mix where consommation_mw is null").fetchone()[0]
    assert total == distinct  # les 2 doublons du fichier ont été supprimés
    assert nulls == 0          # la ligne sans consommation a été écartée


def test_gold_un_jour_par_ligne(db):
    with duckdb.connect(str(db)) as con:
        jours = con.execute("select count(*) from gold.fct_energie_jour").fetchone()[0]
        parts = con.execute(
            "select max(abs(total - 100)) from (select jour, sum(part_pct) total from gold.fct_mix_jour_filiere group by jour)"
        ).fetchone()[0]
    assert jours == 7
    assert parts <= 1
