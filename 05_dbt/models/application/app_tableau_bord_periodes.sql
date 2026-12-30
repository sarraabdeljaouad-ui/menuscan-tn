-- Tableau de bord du gérant (nouvelles fonctions, tâche 10, D-66) : périodes proposées dans le filtre.
--   30j       : les N derniers jours jusqu'à la veille du calcul, sans dépasser la date d'arrêté (macro date_fin_analyse,
--               var ingenierie_jours), comparés aux N jours d'avant
--   ramadan   : le dernier Ramadan des données (dim_date.est_ramadan), sans comparaison. Le filtre n'apparaît que
--               si la période a des données (D-61) : l'application ne montre la ligne que si des sessions existent.
with arrete as (select {{ date_fin_analyse() }} as d, {{ var("ingenierie_jours") }} as n),
ramadan as (
    select min(date) as date_debut, max(date) as date_fin
    from {{ ref('dim_date') }}
    where est_ramadan and date <= (select d from arrete)
      and annee = (select max(annee) from {{ ref('dim_date') }} where est_ramadan and date <= (select d from arrete))
)
select '30j' as periode, 1 as ordre, (d - (n - 1)) as date_debut, d as date_fin,
       (d - (2 * n - 1)) as debut_precedente, (d - n) as fin_precedente
from arrete
union all
select 'ramadan', 2, date_debut, date_fin, null::date, null::date from ramadan where date_debut is not null
