-- Test singulier : une part en pourcentage doit rester entre 0 et 100.
select jour, part_renouvelable_pct
from {{ ref('fct_energie_jour') }}
where part_renouvelable_pct < 0 or part_renouvelable_pct > 100
