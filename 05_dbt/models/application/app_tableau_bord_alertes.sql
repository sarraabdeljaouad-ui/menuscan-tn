-- « À regarder cette semaine » (tâche 10, PO-12 tranché le 13/12/2026), 3 alertes au plus par établissement.
-- Trois types, dans un ordre fixe : 1 plats, 2 délai de préparation, 3 carte saisonnière. Dans un même type, le plus
-- grand écart d'abord. On prend d'abord la meilleure alerte de chaque type, puis on complète avec les suivantes.
--   1 plats   : rupture au moins var alerte_rupture_jours (5) jours sur la période (tous), ou poids mort de l'ingénierie de menu (formule Pro)
--   2 délai   : créneau (jour et moment de la journée, au moins var alerte_delai_min_commandes commandes) où le délai moyen
--               dépasse la moyenne de l'établissement de plus de var alerte_delai_ecart (50 %)
--   3 carte   : aucune carte saisonnière en cours ou à venir dans les 60 jours (rappel ; les dates restent saisies, D-69)
with p as (select date_debut, date_fin from {{ ref('app_tableau_bord_periodes') }} where periode = '30j'),
etabs as (select etablissement_id from {{ ref('dim_etablissement') }} where statut_etablissement = 'actif'),
ruptures as (
    select a.etablissement_id, a.nom_article, count(distinct r.jour) as jours
    from {{ ref('stg_app_ruptures') }} r
    join {{ ref('stg_articles') }} a on a.article_id = r.article_id
    cross join p
    where r.jour between p.date_debut and p.date_fin
    group by a.etablissement_id, a.nom_article
    having count(distinct r.jour) >= {{ var('alerte_rupture_jours') }}
),
plats as (
    select etablissement_id, 1 as type_ordre, 'plats' as type_alerte, jours::numeric / 30 as ecart,
           nom_article || ' : en rupture ' || jours || ' jours sur 30.' as texte, 'menu' as lien
    from ruptures
    union all
    select i.etablissement_id, 1, 'plats',
           1 - i.quantite_ajustee / nullif(i.seuil_popularite, 0),
           i.nom_article || ' : poids mort (peu commandé, marge sous la moyenne).', 'ingenierie'
    from {{ ref('app_ingenierie_menu') }} i
    where i.classe = 'Poids mort'
),
moments as (
    select f.etablissement_id, d.jour_semaine, d.nom_jour,
           case when f.heure < 12 then 'matin' when f.heure < 15 then 'midi' when f.heure < 19 then 'après-midi' else 'soir' end as moment,
           f.delai_service_minutes
    from {{ ref('fait_commande') }} f
    join {{ ref('dim_date') }} d on d.date_id = f.date_id
    cross join p
    where f.est_servie and d.date between p.date_debut and p.date_fin and f.delai_service_minutes is not null
),
moyennes as (select etablissement_id, avg(delai_service_minutes) as moyenne from moments group by etablissement_id),
creneaux as (
    select m.etablissement_id, m.jour_semaine, m.nom_jour, m.moment, avg(m.delai_service_minutes) as delai, count(*) as n
    from moments m group by 1, 2, 3, 4 having count(*) >= {{ var('alerte_delai_min_commandes') }}
),
delais as (
    select c.etablissement_id, 2 as type_ordre, 'delai' as type_alerte, c.delai / mo.moyenne - 1 as ecart,
           initcap(c.nom_jour) || ' ' || c.moment || ' : préparation à ' || round(c.delai) || ' min, contre '
             || round(mo.moyenne) || ' min en moyenne.' as texte, 'tableau' as lien
    from creneaux c join moyennes mo using (etablissement_id)
    where c.delai > (1 + {{ var('alerte_delai_ecart') }}) * mo.moyenne
),
cartes as (
    select e.etablissement_id, 3 as type_ordre, 'carte' as type_alerte, 0::numeric as ecart,
           'Aucune carte saisonnière programmée pour les 60 prochains jours (Ramadan, été). Les dates se saisissent dans Menu.' as texte,
           'menu' as lien
    from etabs e cross join p
    where not exists (select 1 from {{ ref('stg_app_cartes') }} k
                      where k.etablissement_id = e.etablissement_id and k.date_fin >= p.date_fin and k.date_debut <= p.date_fin + 60)
),
toutes as (
    select *, row_number() over (partition by etablissement_id, type_ordre order by ecart desc, texte) as rang_type
    from (select * from plats union all select * from delais union all select * from cartes) x
    where etablissement_id in (select etablissement_id from etabs)
),
classees as (
    select *, row_number() over (partition by etablissement_id order by (rang_type > 1), type_ordre, rang_type) as rang
    from toutes
)
select etablissement_id, rang, type_alerte, texte, lien, round(ecart, 4) as ecart
from classees
where rang <= 3
