"""DAG Airflow : de la donnée brute éCO2mix à l'Energy Dashboard.

1. ingestion : téléchargement des données RTE (API ODRÉ) -> bronze.eco2mix
2. transformation : projet dbt exécuté par Astronomer Cosmos.
   Cosmos lit le projet dbt et crée une tâche Airflow par modèle, seed et test,
   dans l'ordre des dépendances (seed -> silver -> gold, chaque modèle suivi de ses tests).
"""
from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

from airflow.sdk import dag, task
from cosmos import DbtTaskGroup, ExecutionConfig, ProfileConfig, ProjectConfig, RenderConfig
from cosmos.constants import TestBehavior

INCLUDE = Path(__file__).resolve().parents[1] / "include"
DBT_PROJECT = INCLUDE / "energy_dbt"
DB_PATH = INCLUDE / "data" / "energy.duckdb"

profile_config = ProfileConfig(
    profile_name="energy_dbt",
    target_name=os.environ.get("DBT_TARGET", "dev"),
    profiles_yml_filepath=DBT_PROJECT / "profiles.yml",
)


@dag(
    dag_id="energy_pipeline",
    schedule="@daily",
    start_date=datetime(2026, 12, 1),
    catchup=False,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5)},
    tags=["energy", "dbt", "cosmos"],
)
def energy_pipeline():
    @task
    def ingestion_eco2mix() -> int:
        sys.path.insert(0, str(INCLUDE / "ingestion"))
        from fetch_eco2mix import main

        return main(["--days", "30", "--db", str(DB_PATH)])

    transformation = DbtTaskGroup(
        group_id="transformation_dbt",
        project_config=ProjectConfig(DBT_PROJECT, env_vars={"ENERGY_DB": str(DB_PATH)}),
        profile_config=profile_config,
        execution_config=ExecutionConfig(
            dbt_executable_path=os.environ.get(
                "DBT_EXECUTABLE", f"{os.environ.get('AIRFLOW_HOME', '/usr/local/airflow')}/dbt_venv/bin/dbt"
            ),
        ),
        render_config=RenderConfig(test_behavior=TestBehavior.AFTER_EACH),
        operator_args={"install_deps": False},
    )

    ingestion_eco2mix() >> transformation


energy_pipeline()
