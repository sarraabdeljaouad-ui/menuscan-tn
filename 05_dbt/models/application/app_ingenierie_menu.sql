-- Ingénierie de menu (nouvelles fonctions, tâche 8, B1) : classe de chaque article des établissements en formule Pro (D-67),
-- sur les N derniers jours jusqu'à la veille du calcul, sans dépasser la date d'arrêté (macro date_fin_analyse, var ingenierie_jours). Copiée dans l'application (D-57).
-- Règle exacte de K22 (mesure Power BI « K22 Classe (calcul) », page TB-6), avec deux ajouts décidés :
--   D-62 : les jours de rupture sont exclus. Tâche 10 : les jours hors saison (D-69) aussi. La popularité d'un article en rupture est ramenée à ses jours disponibles
--          (quantité × jours de la période / jours disponibles). La marge unitaire reste calculée sur les ventes réelles.
--   D-67 : coût saisi par le gérant s'il existe (statut_cout « saisi ») ; sinon taux estimé de la catégorie, comme K21
--          (« estimé », jamais présenté comme réel). Avec ingenierie_couts_estimes = false, l'article sans coût saisi
--          est « sans coût » : listé à part, hors calcul des seuils (D-62).
-- Populaire : part des quantités servies >= 0,7 / nombre de plats classés. Rentable : marge unitaire >= marge moyenne
-- pondérée par les quantités. Vedette = populaire et rentable ; Cheval de labour = populaire ; Énigme = rentable ;
-- Poids mort = ni l'un ni l'autre. Un article sans vente sur la période n'est pas classé (comme K22).
with periode as (
    select ({{ date_fin_analyse() }} - {{ var("ingenierie_jours") - 1 }}) as date_debut,
           {{ date_fin_analyse() }} as date_fin, {{ var("ingenierie_jours") }} as nb_jours
),
etabs as (
    select etablissement_id from {{ ref('dim_etablissement') }}
    where formule_actuelle = 'Pro' and statut_etablissement = 'actif'
),
ventes as (
    select f.article_id, sum(f.quantite) as quantite, sum(f.montant_ligne_ttc) as ca_ttc,
           sum(f.marge_brute_estimee_ttc) as marge_estimee_ttc, count(distinct f.commande_id) as commandes
    from {{ ref('fait_ligne_commande') }} f, periode p
    where f.est_servie and f.date_id between {{ date_id('p.date_debut') }} and {{ date_id('p.date_fin') }}
    group by f.article_id
),
articles as (
    -- Articles proposés, et articles retirés mais servis sur la période (K22 les compte dans les seuils)
    select a.article_id, a.etablissement_id, a.nom_article, c.nom_categorie, t.taux_cout, a.statut_article
    from {{ ref('stg_articles') }} a
    join etabs e on e.etablissement_id = a.etablissement_id
    left join {{ ref('stg_categories_menu') }} c on c.categorie_id = a.categorie_id
    left join {{ ref('taux_cout_categorie') }} t on t.categorie = c.nom_categorie
    where a.statut_article = 'propose' or a.article_id in (select article_id from ventes)
),
vues as (
    select ev.article_id, count(*) as vues_fiche
    from {{ ref('int_evenements') }} ev, periode p
    where ev.type_evenement = 'vue_article' and ev.horodatage::date between p.date_debut and p.date_fin
    group by ev.article_id
),
jours as (
    select generate_series(date_debut, date_fin, interval '1 day')::date as jour from periode
),
saisons as (
    select ac.article_id, k.date_debut, k.date_fin
    from {{ ref('stg_app_articles_carte') }} ac
    join {{ ref('stg_app_cartes') }} k on k.carte_id = ac.carte_id
),
-- Jours où l'article n'était pas proposé : rupture du jour (D-62) ou hors de toutes ses cartes saisonnières (D-69).
-- Un article rattaché à aucune carte est permanent. Les deux causes se comptent une seule fois par jour.
indisponibilites as (
    select a.article_id, j.jour,
           exists (select 1 from {{ ref('stg_app_ruptures') }} r where r.article_id = a.article_id and r.jour = j.jour) as rupture,
           exists (select 1 from saisons s where s.article_id = a.article_id)
             and not exists (select 1 from saisons s where s.article_id = a.article_id and j.jour between s.date_debut and s.date_fin)
               as hors_saison
    from articles a cross join jours j
),
ruptures as (
    select article_id,
           count(*) filter (where rupture) as jours_rupture,
           count(*) filter (where hors_saison and not rupture) as jours_hors_saison,
           count(*) filter (where rupture or hors_saison) as jours_indisponibles
    from indisponibilites
    group by article_id
),
base as (
    select a.*, p.date_debut, p.date_fin, p.nb_jours,
           coalesce(v.quantite, 0) as quantite, coalesce(v.ca_ttc, 0) as ca_ttc, coalesce(v.commandes, 0) as commandes,
           coalesce(vu.vues_fiche, 0) as vues_fiche, coalesce(r.jours_rupture, 0) as jours_rupture,
           coalesce(r.jours_hors_saison, 0) as jours_hors_saison,
           p.nb_jours - coalesce(r.jours_indisponibles, 0) as jours_disponibles,
           co.cout_revient,
           case when co.cout_revient is not null then 'saisi'
                when {{ var("ingenierie_couts_estimes") }} and a.taux_cout is not null then 'estimé'
                else 'sans coût' end as statut_cout,
           case when co.cout_revient is not null then coalesce(v.ca_ttc, 0) - coalesce(v.quantite, 0) * co.cout_revient
                when {{ var("ingenierie_couts_estimes") }} and a.taux_cout is not null then coalesce(v.marge_estimee_ttc, 0)
           end as marge_ttc
    from articles a
    cross join periode p
    left join ventes v on v.article_id = a.article_id
    left join vues vu on vu.article_id = a.article_id
    left join ruptures r on r.article_id = a.article_id
    left join {{ ref('stg_app_couts_revient') }} co on co.article_id = a.article_id
),
classes as (
    select *,
           case when jours_disponibles > 0 then quantite * nb_jours::numeric / jours_disponibles else 0 end
               as quantite_ajustee,
           quantite > 0 and statut_cout <> 'sans coût' and jours_disponibles > 0 as est_classe
    from base
),
seuils as (
    select etablissement_id, count(*) as nb_plats, sum(quantite_ajustee) as quantite_ajustee_etab,
           sum(marge_ttc) / nullif(sum(quantite), 0) as seuil_marge_unitaire
    from classes where est_classe
    group by etablissement_id
)
select
    c.etablissement_id, c.article_id, c.nom_article, c.nom_categorie, c.statut_article, c.date_debut, c.date_fin, c.nb_jours,
    c.vues_fiche, c.commandes, c.quantite, c.jours_rupture, c.jours_hors_saison, c.jours_disponibles,
    round(c.quantite_ajustee, 2) as quantite_ajustee,
    c.ca_ttc, c.statut_cout, c.cout_revient, round(c.marge_ttc, 3) as marge_ttc,
    round(c.marge_ttc / nullif(c.quantite, 0), 3) as marge_unitaire,
    s.nb_plats,
    round(0.7 * s.quantite_ajustee_etab / s.nb_plats, 2) as seuil_popularite,
    round(s.seuil_marge_unitaire, 3) as seuil_marge_unitaire,
    case when c.est_classe then
        case when c.quantite_ajustee / s.quantite_ajustee_etab >= 0.7 / s.nb_plats
                  and c.marge_ttc / c.quantite >= s.seuil_marge_unitaire then 'Vedette'
             when c.quantite_ajustee / s.quantite_ajustee_etab >= 0.7 / s.nb_plats then 'Cheval de labour'
             when c.marge_ttc / c.quantite >= s.seuil_marge_unitaire then 'Énigme'
             else 'Poids mort' end
    end as classe
from classes c
left join seuils s on s.etablissement_id = c.etablissement_id
