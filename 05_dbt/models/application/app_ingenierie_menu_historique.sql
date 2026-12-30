-- Historique des classes de l'ingénierie de menu (nouvelles fonctions, amélioration B2) : classe K22 de chaque article des
-- établissements Pro actifs, mois par mois, sur les N derniers mois complets (var ingenierie_historique_mois, 6 par défaut).
-- Le dernier mois est le mois précédant la veille du calcul (macro date_fin_analyse), comme la Vue 360 : un mois en cours
-- n'est jamais classé. Mêmes règles que app_ingenierie_menu, appliquées à chaque mois : jours de rupture et hors saison
-- exclus (D-62, D-69), coût saisi ou taux estimé de la catégorie (D-67), seuils recalculés chaque mois.
-- Limite : le coût saisi est le coût actuel (pas d'historique des coûts) ; il s'applique à tous les mois.
with fin as (
    select (date_trunc('month', {{ date_fin_analyse() }} + 1) - interval '1 day')::date as fin_mois_complet
),
mois as (
    select m::date as mois, (m + interval '1 month - 1 day')::date as date_fin,
           extract(day from (m + interval '1 month - 1 day'))::int as nb_jours
    from fin, generate_series(date_trunc('month', fin_mois_complet) - interval '{{ var("ingenierie_historique_mois") - 1 }} months',
                              date_trunc('month', fin_mois_complet), interval '1 month') m
),
etabs as (
    select etablissement_id from {{ ref('dim_etablissement') }}
    where formule_actuelle = 'Pro' and statut_etablissement = 'actif'
),
ventes as (
    select m.mois, f.article_id, sum(f.quantite) as quantite, sum(f.montant_ligne_ttc) as ca_ttc,
           sum(f.marge_brute_estimee_ttc) as marge_estimee_ttc
    from {{ ref('fait_ligne_commande') }} f
    join mois m on f.date_id between {{ date_id('m.mois') }} and {{ date_id('m.date_fin') }}
    where f.est_servie
    group by m.mois, f.article_id
),
articles as (
    select a.article_id, a.etablissement_id, a.nom_article, c.nom_categorie, t.taux_cout
    from {{ ref('stg_articles') }} a
    join etabs e on e.etablissement_id = a.etablissement_id
    left join {{ ref('stg_categories_menu') }} c on c.categorie_id = a.categorie_id
    left join {{ ref('taux_cout_categorie') }} t on t.categorie = c.nom_categorie
    where a.article_id in (select article_id from ventes)
),
jours as (
    select m.mois, j::date as jour
    from mois m, generate_series(m.mois, m.date_fin, interval '1 day') j
),
saisons as (
    select ac.article_id, k.date_debut, k.date_fin
    from {{ ref('stg_app_articles_carte') }} ac
    join {{ ref('stg_app_cartes') }} k on k.carte_id = ac.carte_id
),
indisponibles as (
    select j.mois, a.article_id, count(*) as jours_indisponibles
    from articles a cross join jours j
    where exists (select 1 from {{ ref('stg_app_ruptures') }} r where r.article_id = a.article_id and r.jour = j.jour)
       or (exists (select 1 from saisons s where s.article_id = a.article_id)
           and not exists (select 1 from saisons s where s.article_id = a.article_id and j.jour between s.date_debut and s.date_fin))
    group by j.mois, a.article_id
),
base as (
    select v.mois, m.nb_jours, a.etablissement_id, a.article_id, a.nom_article, a.nom_categorie, v.quantite,
           m.nb_jours - coalesce(i.jours_indisponibles, 0) as jours_disponibles,
           case when co.cout_revient is not null then 'saisi'
                when {{ var("ingenierie_couts_estimes") }} and a.taux_cout is not null then 'estimé'
                else 'sans coût' end as statut_cout,
           case when co.cout_revient is not null then v.ca_ttc - v.quantite * co.cout_revient
                when {{ var("ingenierie_couts_estimes") }} and a.taux_cout is not null then v.marge_estimee_ttc
           end as marge_ttc
    from ventes v
    join articles a on a.article_id = v.article_id
    join mois m on m.mois = v.mois
    left join indisponibles i on i.mois = v.mois and i.article_id = v.article_id
    left join {{ ref('stg_app_couts_revient') }} co on co.article_id = a.article_id
),
classes as (
    select *,
           case when jours_disponibles > 0 then quantite * nb_jours::numeric / jours_disponibles else 0 end as quantite_ajustee
    from base
    where quantite > 0 and statut_cout <> 'sans coût' and jours_disponibles > 0
),
seuils as (
    select mois, etablissement_id, count(*) as nb_plats, sum(quantite_ajustee) as quantite_ajustee_etab,
           sum(marge_ttc) / nullif(sum(quantite), 0) as seuil_marge_unitaire
    from classes
    group by mois, etablissement_id
)
select
    c.etablissement_id, c.article_id, c.nom_article, c.nom_categorie, c.mois, c.quantite,
    round(c.quantite_ajustee, 2) as quantite_ajustee, round(c.marge_ttc / c.quantite, 3) as marge_unitaire, c.statut_cout,
    case when c.quantite_ajustee / s.quantite_ajustee_etab >= 0.7 / s.nb_plats
              and c.marge_ttc / c.quantite >= s.seuil_marge_unitaire then 'Vedette'
         when c.quantite_ajustee / s.quantite_ajustee_etab >= 0.7 / s.nb_plats then 'Cheval de labour'
         when c.marge_ttc / c.quantite >= s.seuil_marge_unitaire then 'Énigme'
         else 'Poids mort' end as classe
from classes c
join seuils s on s.mois = c.mois and s.etablissement_id = c.etablissement_id
