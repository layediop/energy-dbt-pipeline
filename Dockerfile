# Image Astro Runtime (Airflow 3). Si cette version n'existe plus,
# lance `astro dev init` dans un dossier vide et recopie sa première ligne ici.
FROM astrocrpublic.azurecr.io/runtime:3.1-5

# dbt est installé dans un environnement virtuel séparé pour éviter
# les conflits de dépendances avec Airflow (recommandation Astronomer / Cosmos).
RUN python -m venv dbt_venv && . dbt_venv/bin/activate && \
    pip install --no-cache-dir dbt-duckdb==1.11.1 && deactivate
