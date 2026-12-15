-- Couche gold : indicateurs journaliers pour l'Energy Dashboard.
-- Énergie (MWh) = puissance (MW) x 0,25 h pour un pas de 15 minutes.
with quart_heure as (
    select * from {{ ref('stg_eco2mix') }}
)

select
    jour,
    count(*)                                         as nb_quarts_heure,
    -- Journée complète : 96 quarts d'heure (92 ou 100 les jours de changement d'heure).
    count(*) >= 92                                   as jour_complet,
    round(sum(consommation_mw) * 0.25, 0)            as consommation_mwh,
    round(max(consommation_mw), 0)                   as pic_consommation_mw,
    round(sum(coalesce(nucleaire_mw, 0))   * 0.25, 0) as nucleaire_mwh,
    round(sum(coalesce(eolien_mw, 0))      * 0.25, 0) as eolien_mwh,
    round(sum(coalesce(solaire_mw, 0))     * 0.25, 0) as solaire_mwh,
    round(sum(coalesce(hydraulique_mw, 0)) * 0.25, 0) as hydraulique_mwh,
    round(sum(coalesce(bioenergies_mw, 0)) * 0.25, 0) as bioenergies_mwh,
    round(sum(coalesce(gaz_mw, 0) + coalesce(charbon_mw, 0) + coalesce(fioul_mw, 0)) * 0.25, 0) as fossile_mwh,
    round(100.0 * sum(coalesce(eolien_mw, 0) + coalesce(solaire_mw, 0) + coalesce(hydraulique_mw, 0) + coalesce(bioenergies_mw, 0))
        / nullif(sum(coalesce(nucleaire_mw, 0) + coalesce(eolien_mw, 0) + coalesce(solaire_mw, 0) + coalesce(hydraulique_mw, 0)
                   + coalesce(bioenergies_mw, 0) + coalesce(gaz_mw, 0) + coalesce(charbon_mw, 0) + coalesce(fioul_mw, 0)), 0), 1)
                                                     as part_renouvelable_pct,
    round(avg(taux_co2_g_kwh), 1)                    as co2_moyen_g_kwh,
    -- Qualité de la prévision de la veille : erreur absolue moyenne en %.
    round(100.0 * avg(abs(prevision_j1_mw - consommation_mw) / nullif(consommation_mw, 0)), 2)
                                                     as erreur_prevision_j1_pct
from quart_heure
group by jour