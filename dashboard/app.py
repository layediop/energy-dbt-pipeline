"""Energy Dashboard (Streamlit) : lit les tables gold produites par dbt.

Lancer : streamlit run dashboard/app.py
"""
import os
from pathlib import Path

import altair as alt
import duckdb
import streamlit as st

DB = Path(os.environ.get("ENERGY_DB", Path(__file__).resolve().parents[1] / "include" / "data" / "energy.duckdb"))
COULEURS = {"Nucléaire": "#F2B701", "Renouvelable": "#2E9E5B", "Fossile": "#7A4E2D"}

st.set_page_config(page_title="Energy Dashboard – France", layout="wide")
st.title("⚡ Energy Dashboard – électricité en France")
st.caption("Source : éCO2mix (RTE, open data ODRÉ) · Pipeline : Python → dbt (bronze / silver / gold) → Airflow + Cosmos")

if not DB.exists():
    st.error(f"Base introuvable : {DB}. Lance d'abord l'ingestion puis `dbt build`.")
    st.stop()

with duckdb.connect(str(DB), read_only=True) as con:
    jour = con.sql("select * from gold.fct_energie_jour order by jour").df()
    mix = con.sql(
        "select m.* from gold.fct_mix_jour_filiere m "
        "join gold.fct_energie_jour j using (jour) where j.jour_complet order by jour"
    ).df()

# On n'affiche que les journées complètes : la journée en cours fausserait les totaux.
en_cours = jour[~jour["jour_complet"]]
jour = jour[jour["jour_complet"]].copy()
if jour.empty:
    st.warning("Aucune journée complète pour l'instant.")
    st.stop()

dernier = jour.iloc[-1]
st.subheader(f"Dernière journée complète : {dernier.jour:%d/%m/%Y}")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Consommation", f"{dernier.consommation_mwh / 1000:,.0f} GWh".replace(",", " "))
c2.metric("Pic de consommation", f"{dernier.pic_consommation_mw / 1000:,.1f} GW")
c3.metric("Part renouvelable", f"{dernier.part_renouvelable_pct:.1f} %")
c4.metric("CO₂ moyen", f"{dernier.co2_moyen_g_kwh:.0f} g/kWh")
if not en_cours.empty:
    st.caption(f"Journée en cours exclue ({en_cours.iloc[-1].nb_quarts_heure} quarts d'heure sur 96).")

axe_jour = alt.X("jour:T", title=None, axis=alt.Axis(format="%d/%m"))

st.subheader("Consommation journalière (GWh)")
jour["consommation_gwh"] = jour["consommation_mwh"] / 1000
st.altair_chart(
    alt.Chart(jour).mark_line(point=True).encode(
        axe_jour, alt.Y("consommation_gwh:Q", title="GWh"),
        tooltip=[alt.Tooltip("jour:T", format="%d/%m/%Y"), alt.Tooltip("consommation_gwh:Q", format=",.0f")],
    ),
    width="stretch",
)

st.subheader("Mix de production par famille (GWh)")
par_famille = mix.groupby(["jour", "famille"], as_index=False)["production_mwh"].sum()
par_famille["production_gwh"] = par_famille["production_mwh"] / 1000
st.altair_chart(
    alt.Chart(par_famille).mark_bar().encode(
        alt.X("jour:O", title=None, timeUnit="yearmonthdate", axis=alt.Axis(format="%d/%m", labelAngle=0)),
        alt.Y("production_gwh:Q", title="GWh"),
        alt.Color("famille:N", scale=alt.Scale(domain=list(COULEURS), range=list(COULEURS.values())), title="Famille"),
        tooltip=[alt.Tooltip("jour:T", format="%d/%m/%Y"), "famille:N", alt.Tooltip("production_gwh:Q", format=",.0f")],
    ),
    width="stretch",
)

col_a, col_b = st.columns(2)
with col_a:
    st.subheader("Part renouvelable (%)")
    st.altair_chart(
        alt.Chart(jour).mark_line(point=True, color=COULEURS["Renouvelable"]).encode(
            axe_jour, alt.Y("part_renouvelable_pct:Q", title="%")),
        width="stretch",
    )
with col_b:
    st.subheader("Erreur de la prévision J-1 (%)")
    st.altair_chart(
        alt.Chart(jour).mark_line(point=True).encode(
            axe_jour, alt.Y("erreur_prevision_j1_pct:Q", title="%")),
        width="stretch",
    )

with st.expander("Données gold (fct_energie_jour)"):
    tableau = jour.drop(columns=["consommation_gwh"]).copy()
    tableau["jour"] = tableau["jour"].dt.strftime("%d/%m/%Y")
    st.dataframe(tableau, width="stretch", hide_index=True)