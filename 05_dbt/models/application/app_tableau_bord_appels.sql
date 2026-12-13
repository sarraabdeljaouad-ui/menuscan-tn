-- Tableau de bord du gérant (tâche 10, D-60) : prise en charge des appels faits dans l'application, sur 30 jours.
-- Aucun détail par serveur (un seul compte serveur par établissement, et pas de statistiques par personne).
with p as (select date_debut, date_fin from {{ ref('app_tableau_bord_periodes') }} where periode = '30j')
select a.etablissement_id,
       count(*) as appels,
       count(a.date_heure_prise) as appels_pris,
       round(avg(a.delai_prise_min), 2) as delai_moyen_min,
       round(count(*) filter (where a.delai_prise_min < 3)::numeric / nullif(count(a.date_heure_prise), 0), 4) as part_moins_3_min
from {{ ref('stg_app_appels') }} a cross join p
where a.date_heure_appel::date between p.date_debut and p.date_fin
group by a.etablissement_id
