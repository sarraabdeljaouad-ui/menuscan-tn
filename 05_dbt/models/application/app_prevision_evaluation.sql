-- Indicateur K28 du référentiel des KPI (AJ-2).
-- Évaluation de la prévision d'affluence (nouvelles fonctions, amélioration C4), par établissement : sur les 4 dernières
-- semaines connues (var prevision_eval_jours), chaque jour est prévu comme le ferait app_prevision_affluence à la veille
-- de cette période (moyenne des mêmes jours sur les N semaines d'avant, jours de Ramadan exclus), puis comparé au réel.
-- Référence naïve : « comme le même jour de la semaine précédente ». Erreur absolue moyenne en commandes par jour.
with arrete as (select {{ date_fin_analyse() }} as d, {{ var("prevision_semaines") }} as n, {{ var("prevision_eval_jours") }} as e),
bornes as (select d - e + 1 as eval_debut, d as eval_fin, d - e - 7 * n + 1 as hist_debut, d - e as hist_fin from arrete),
cal as (
    select dd.date_id, dd.date, dd.jour_semaine, dd.est_ramadan from {{ ref('dim_date') }} dd, bornes b
    where dd.date between b.hist_debut and b.eval_fin
),
comptes as (
    select f.etablissement_id, f.date_id, count(*) as commandes
    from {{ ref('fait_commande') }} f join cal c on c.date_id = f.date_id
    where f.est_servie
    group by f.etablissement_id, f.date_id
),
etabs as (select distinct etablissement_id from comptes),
par_jour as (
    select e.etablissement_id, c.date, c.jour_semaine, c.est_ramadan, coalesce(k.commandes, 0) as commandes
    from etabs e cross join cal c
    left join comptes k on k.etablissement_id = e.etablissement_id and k.date_id = c.date_id
),
modele as (
    select p.etablissement_id, p.jour_semaine, avg(p.commandes) as prevue
    from par_jour p, bornes b
    where p.date between b.hist_debut and b.hist_fin and not p.est_ramadan
    group by p.etablissement_id, p.jour_semaine
),
evals as (
    select p.etablissement_id, p.date, p.commandes as reel, m.prevue, q.commandes as naive
    from par_jour p
    cross join bornes b
    join modele m on m.etablissement_id = p.etablissement_id and m.jour_semaine = p.jour_semaine
    join par_jour q on q.etablissement_id = p.etablissement_id and q.date = p.date - 7
    where p.date between b.eval_debut and b.eval_fin and not p.est_ramadan
)
select e.etablissement_id, min(e.date) as date_debut, max(e.date) as date_fin, count(*) as jours,
       round(avg(e.reel), 2) as commandes_par_jour,
       round(avg(abs(e.reel - e.prevue)), 2) as erreur_moyenne,
       round(avg(abs(e.reel - e.naive)), 2) as erreur_naive
from evals e
group by e.etablissement_id
