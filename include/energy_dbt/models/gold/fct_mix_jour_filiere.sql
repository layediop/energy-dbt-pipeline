-- Couche gold : production par jour et par filière (format long, idéal pour les graphiques).
with jour as (
    select * from {{ ref('fct_energie_jour') }}
),

production as (
    select jour, 'nucleaire'   as filiere, nucleaire_mwh   as production_mwh from jour
    union all select jour, 'eolien',      eolien_mwh      from jour
    union all select jour, 'solaire',     solaire_mwh     from jour
    union all select jour, 'hydraulique', hydraulique_mwh from jour
    union all select jour, 'bioenergies', bioenergies_mwh from jour
),

fossile as (
    select q.jour, f.filiere,
           round(sum(case f.filiere when 'gaz' then coalesce(q.gaz_mw, 0)
                                    when 'charbon' then coalesce(q.charbon_mw, 0)
                                    else coalesce(q.fioul_mw, 0) end) * 0.25, 0) as production_mwh
    from {{ ref('stg_eco2mix') }} q
    cross join (select 'gaz' as filiere union all select 'charbon' union all select 'fioul') f
    group by q.jour, f.filiere
),

tout as (
    select * from production
    union all
    select * from fossile
)

select
    t.jour,
    t.filiere,
    r.libelle,
    r.famille,
    r.renouvelable,
    t.production_mwh,
    round(100.0 * t.production_mwh / nullif(sum(t.production_mwh) over (partition by t.jour), 0), 1) as part_pct
from tout t
left join {{ ref('filieres') }} r on t.filiere = r.filiere
