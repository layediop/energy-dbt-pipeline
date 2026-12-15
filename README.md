# ⚡ Energy dbt Pipeline – de la donnée brute à l'Energy Dashboard

Pipeline de données automatisé sur les données **éCO2mix de RTE** (consommation et production
d'électricité en France, au pas de 15 minutes, open data ODRÉ).

**Stack :** Python · **dbt** (DuckDB en local, Databricks en option) · **Apache Airflow** + **Astronomer Cosmos** · Streamlit · GitHub Actions

```mermaid
flowchart LR
    A[API ODRÉ<br/>éCO2mix RTE] -->|Python| B[(bronze.eco2mix<br/>données brutes)]
    B -->|dbt| C[(silver.stg_eco2mix<br/>nettoyé, typé, dédoublonné)]
    C -->|dbt| D[(gold.fct_energie_jour)]
    C -->|dbt| E[(gold.fct_mix_jour_filiere)]
    S[seed filieres] --> E
    D --> F[Energy Dashboard<br/>Streamlit / Power BI]
    E --> F
    G[Airflow + Cosmos<br/>@daily] -.orchestre.-> A
    G -.une tâche par modèle dbt.-> C
```

## Ce que fait le pipeline

| Couche | Contenu | Outil |
|---|---|---|
| **Bronze** | Données brutes téléchargées depuis l'API ODRÉ, schéma stabilisé | `include/ingestion/fetch_eco2mix.py` |
| **Silver** | Typage, conversion en heure de Paris, suppression des doublons et des lignes sans consommation | `stg_eco2mix` (vue dbt) |
| **Gold** | Indicateurs journaliers : consommation (MWh), pic (MW), production par filière, **part renouvelable**, **CO₂ moyen**, **erreur de la prévision J-1** | `fct_energie_jour`, `fct_mix_jour_filiere` |

### Qualité des données : 21 tests dbt
- tests standards : `unique`, `not_null`, `accepted_values`, `relationships` (vers le référentiel `filieres`) ;
- test générique maison `valeur_positive` (aucune puissance négative) ;
- tests singuliers : part renouvelable entre 0 et 100 %, somme des parts du mix = 100 %.

### Orchestration
Le DAG `energy_pipeline` (Airflow 3, quotidien) lance l'ingestion, puis **Astronomer Cosmos**
transforme le projet dbt en tâches Airflow : une tâche `run` et une tâche `test` par modèle,
exécutées dans l'ordre des dépendances (seed → silver → gold).

```
ingestion_eco2mix
 ├─> filieres.seed ─> filieres.test ─────────────────────────────┐
 └─> stg_eco2mix.run ─> stg_eco2mix.test ─> fct_energie_jour.run ─> fct_energie_jour.test ─> fct_mix_jour_filiere.run ─> .test
```

### Un même code, deux moteurs
Le projet dbt tourne sur **DuckDB** (local, gratuit) et sur **Databricks**. La seule différence
de syntaxe (conversion de fuseau horaire) est gérée par la macro `to_paris_time` avec `adapter.dispatch`.
Voir [`databricks/README.md`](databricks/README.md).

## Lancer le projet

### Option 1 – sans Docker (le plus simple)
```bash
python -m venv .venv
.venv\Scripts\activate            # Windows  (Mac/Linux : source .venv/bin/activate)
pip install -r requirements-dev.txt

python include/ingestion/fetch_eco2mix.py --days 30   # vraies données RTE (30 derniers jours)
cd include/energy_dbt
dbt build --profiles-dir .                            # modèles + 21 tests
cd ../..
streamlit run dashboard/app.py                        # Energy Dashboard
```

### Option 2 – avec Airflow + Cosmos (Astro CLI, nécessite Docker Desktop)
```bash
astro dev start
```
Puis ouvrir http://localhost:8080, activer le DAG `energy_pipeline` et le lancer.

### Tests automatiques
```bash
pytest -q
```
La CI GitHub Actions rejoue l'ingestion, `dbt build` et `pytest` à chaque push.
Elle utilise un **petit jeu de données synthétique** (`tests/fixtures/eco2mix_sample_synthetique.csv`,
7 jours, avec 2 doublons et 1 valeur manquante volontaires) pour être rapide et reproductible.
Les vraies données viennent de l'API ODRÉ lors de l'exécution normale.

## Structure
```
dags/energy_pipeline.py        DAG Airflow (ingestion + DbtTaskGroup Cosmos)
include/ingestion/             ingestion Python -> bronze
include/energy_dbt/            projet dbt (silver, gold, seeds, macros, tests)
dashboard/app.py               Energy Dashboard Streamlit
databricks/README.md           exécution sur Databricks Free Edition
tests/                         tests pytest + jeu de test
Dockerfile, requirements.txt   projet Astro (Airflow)
```

## Source des données
éCO2mix – RTE, via la plateforme open data ODRÉ (jeu `eco2mix-national-tr`), licence Etalab 2.0.

---
Projet personnel réalisé par **Abdoulaye Diop** – Data Analyst · [GitHub](https://github.com/layediop) · [LinkedIn](https://linkedin.com/in/abdoulaye~diop)
