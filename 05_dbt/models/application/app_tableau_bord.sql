-- Tableau de bord du gérant (nouvelles fonctions, tâche 10, D-66, maquette Gérant 2) : indicateurs par établissement et par
-- période, calculés ici et copiés dans l'application (D-57). « Aujourd'hui » reste calculé en direct par l'application.
-- Mêmes définitions que Power BI : K13 taux de commande (sessions des formules avec commande), K14 panier moyen
-- (chiffre servi / commandes servies), K20 étapes du parcours ; délai de service = délai moyen des commandes servies.
-- « Articles » = unités (D-58). Note des clients : avis laissés dans l'application (copiés par D-63).
with p as (select * from {{ ref('app_tableau_bord_periodes') }}),
etabs as (select etablissement_id from {{ ref('dim_etablissement') }} where statut_etablissement = 'actif'),
cmd as (
    select f.etablissement_id, d.date, f.est_servie, f.montant_total_ttc, f.delai_service_minutes, f.nb_articles
    from {{ ref('fait_commande') }} f join {{ ref('dim_date') }} d on d.date_id = f.date_id
),
ses as (
    select s.etablissement_id, d.date, s.a_vu_article, s.a_ajoute_panier, s.a_commande, fo.inclut_commande
    from {{ ref('fait_session') }} s
    join {{ ref('dim_date') }} d on d.date_id = s.date_id
    join {{ ref('dim_formule') }} fo on fo.formule_id = s.formule_id
),
avis as (select etablissement_id, date_heure::date as date, note from {{ ref('stg_app_avis') }}),
mesure as (
    select e.etablissement_id, p.periode, p.ordre, p.date_debut, p.date_fin,
        (select sum(montant_total_ttc) from cmd where cmd.etablissement_id = e.etablissement_id and est_servie and date between p.date_debut and p.date_fin) as ca_servi,
        (select count(*) from cmd where cmd.etablissement_id = e.etablissement_id and est_servie and date between p.date_debut and p.date_fin) as commandes_servies,
        (select sum(nb_articles) from cmd where cmd.etablissement_id = e.etablissement_id and est_servie and date between p.date_debut and p.date_fin) as articles_servis,
        (select avg(delai_service_minutes) from cmd where cmd.etablissement_id = e.etablissement_id and est_servie and date between p.date_debut and p.date_fin) as delai_service,
        (select sum(montant_total_ttc) from cmd where cmd.etablissement_id = e.etablissement_id and est_servie and date between p.debut_precedente and p.fin_precedente) as ca_precedent,
        (select count(*) from cmd where cmd.etablissement_id = e.etablissement_id and est_servie and date between p.debut_precedente and p.fin_precedente) as commandes_precedentes,
        (select avg(delai_service_minutes) from cmd where cmd.etablissement_id = e.etablissement_id and est_servie and date between p.debut_precedente and p.fin_precedente) as delai_precedent,
        (select count(*) from ses where ses.etablissement_id = e.etablissement_id and date between p.date_debut and p.date_fin) as sessions,
        (select count(*) filter (where a_vu_article) from ses where ses.etablissement_id = e.etablissement_id and date between p.date_debut and p.date_fin) as sessions_article,
        (select count(*) filter (where inclut_commande) from ses where ses.etablissement_id = e.etablissement_id and date between p.date_debut and p.date_fin) as sessions_avec_commande_possible,
        (select count(*) filter (where inclut_commande and a_ajoute_panier) from ses where ses.etablissement_id = e.etablissement_id and date between p.date_debut and p.date_fin) as sessions_panier,
        (select count(*) filter (where inclut_commande and a_commande) from ses where ses.etablissement_id = e.etablissement_id and date between p.date_debut and p.date_fin) as sessions_commande,
        (select count(*) from avis where avis.etablissement_id = e.etablissement_id and date between p.date_debut and p.date_fin) as nb_avis,
        (select avg(note) from avis where avis.etablissement_id = e.etablissement_id and date between p.date_debut and p.date_fin) as note_moyenne
    from etabs e cross join p
)
select etablissement_id, periode, ordre, date_debut, date_fin,
       coalesce(ca_servi, 0) as ca_servi, commandes_servies, coalesce(articles_servis, 0) as articles_servis,
       round(ca_servi / nullif(commandes_servies, 0), 3) as panier_moyen,
       round(sessions_commande::numeric / nullif(sessions_avec_commande_possible, 0), 4) as taux_commande,
       round(delai_service, 1) as delai_service,
       ca_precedent, commandes_precedentes,
       round(ca_precedent / nullif(commandes_precedentes, 0), 3) as panier_precedent,
       round(delai_precedent, 1) as delai_precedent,
       sessions, sessions_article, sessions_avec_commande_possible, sessions_panier, sessions_commande,
       nb_avis, round(note_moyenne, 2) as note_moyenne
from mesure
