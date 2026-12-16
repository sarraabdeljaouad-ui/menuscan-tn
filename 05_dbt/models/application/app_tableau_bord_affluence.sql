-- Tableau de bord du gérant (tâche 10, maquette Gérant 2, TB-7) : commandes servies par jour de la semaine et par heure,
-- sur la période de 30 jours. Les cases sans commande ne sont pas écrites (l'application les affiche vides).
with p as (select date_debut, date_fin from {{ ref('app_tableau_bord_periodes') }} where periode = '30j')
select f.etablissement_id, d.jour_semaine, f.heure, count(*) as commandes_servies
from {{ ref('fait_commande') }} f
join {{ ref('dim_date') }} d on d.date_id = f.date_id
cross join p
where f.est_servie and d.date between p.date_debut and p.date_fin
group by f.etablissement_id, d.jour_semaine, f.heure
