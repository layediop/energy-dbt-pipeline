-- Couche silver : données nettoyées, typées et dédoublonnées.
with source as (
    select * from {{ source('bronze', 'eco2mix') }}
),

dedoublonne as (
    -- On garde une seule ligne par horodatage (la plus récemment ingérée).
    select
        *,
        row_number() over (partition by date_heure order by _ingested_at desc) as rang
    from source
)

select
    cast(date_heure as timestamp)                         as horodatage_utc,
    {{ to_paris_time('date_heure') }}                     as horodatage_paris,
    cast({{ to_paris_time('date_heure') }} as date)       as jour,
    cast(consommation  as double) as consommation_mw,
    cast(prevision_j1  as double) as prevision_j1_mw,
    cast(prevision_j   as double) as prevision_j_mw,
    cast(nucleaire     as double) as nucleaire_mw,
    cast(eolien        as double) as eolien_mw,
    cast(solaire       as double) as solaire_mw,
    cast(hydraulique   as double) as hydraulique_mw,
    cast(bioenergies   as double) as bioenergies_mw,
    cast(gaz           as double) as gaz_mw,
    cast(charbon       as double) as charbon_mw,
    cast(fioul         as double) as fioul_mw,
    cast(pompage       as double) as pompage_mw,
    cast(ech_physiques as double) as echanges_mw,
    cast(taux_co2      as double) as taux_co2_g_kwh
from dedoublonne
where rang = 1
  and consommation is not null   -- les lignes sans consommation ne sont pas exploitables
