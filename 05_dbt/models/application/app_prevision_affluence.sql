-- Prévision d'affluence (nouvelles fonctions, amélioration C4) : commandes servies attendues par jour de la semaine et par heure
-- pour les 7 jours qui suivent la veille du calcul (macro date_fin_analyse). Méthode : moyenne saisonnière, la moyenne
-- des mêmes jour et heure sur les N dernières semaines (var prevision_semaines, 8 par défaut), jours de Ramadan exclus
-- (leur rythme est différent, comparé à part par C3). L'évaluation est dans app_prevision_evaluation.
with arrete as (select {{ date_fin_analyse() }} as d, {{ var("prevision_semaines") }} as n),
jours as (
    select dd.date_id, dd.jour_semaine from {{ ref('dim_date') }} dd, arrete a
    where dd.date between a.d - 7 * a.n + 1 and a.d and not dd.est_ramadan
),
nb as (select jour_semaine, count(*) as nb_jours from jours group by jour_semaine)
select f.etablissement_id, j.jour_semaine, f.heure, round(count(*)::numeric / nb.nb_jours, 2) as commandes_prevues
from {{ ref('fait_commande') }} f
join jours j on j.date_id = f.date_id
join nb on nb.jour_semaine = j.jour_semaine
where f.est_servie
group by f.etablissement_id, j.jour_semaine, f.heure, nb.nb_jours
