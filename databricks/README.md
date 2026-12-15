# Exécuter le projet dbt sur Databricks (Free Edition)

1. Crée un compte gratuit **Databricks Free Edition**.
2. Lance l'ingestion en local pour produire le CSV brut :
   `python include/ingestion/fetch_eco2mix.py --days 30 --export-csv include/data/eco2mix.csv`
3. Dans Databricks : **Catalog → workspace → Create schema `bronze`**, puis
   **Create table → Upload file** avec `eco2mix.csv` (séparateur `;`), nom de table `eco2mix`.
4. Récupère les infos de connexion : **SQL Warehouses → ton warehouse → Connection details**
   (Server hostname, HTTP path) et crée un **token** (Settings → Developer → Access tokens).
5. En local :
   ```bash
   pip install dbt-databricks
   export DBT_TARGET=databricks
   export DATABRICKS_HOST=<server hostname>
   export DATABRICKS_HTTP_PATH=<http path>
   export DATABRICKS_TOKEN=<token>
   cd include/energy_dbt && dbt build --profiles-dir .
   ```
Le même code dbt tourne sur DuckDB et sur Databricks : la seule différence de syntaxe
(conversion de fuseau horaire) est gérée par la macro `to_paris_time` avec `adapter.dispatch`.

⚠️ Ne mets jamais ton token dans le code ni sur GitHub.
