-- Test singulier : pour chaque jour, les parts du mix doivent faire environ 100 %.
select jour, sum(part_pct) as total
from {{ ref('fct_mix_jour_filiere') }}
group by jour
having abs(sum(part_pct) - 100) > 1
