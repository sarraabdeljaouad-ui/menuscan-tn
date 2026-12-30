-- Comparaison d'une saison à l'autre (nouvelles fonctions, amélioration C3) : chaque Ramadan des données, par établissement,
-- comparé au Ramadan de l'année précédente. Seuls les jours de Ramadan jusqu'à la veille du calcul comptent
-- (macro date_fin_analyse). Part du soir : commandes servies à partir de 19 h ou avant 2 h, comme K23 dans Power BI.
with arrete as (select {{ date_fin_analyse() }} as d),
jours as (
    select d.date_id, d.date, d.annee from {{ ref('dim_date') }} d, arrete a
    where d.est_ramadan and d.date <= a.d
),
nb_jours as (select annee, count(*) as jours, min(date) as date_debut, max(date) as date_fin from jours group by annee),
cmd as (
    select f.etablissement_id, j.annee, count(*) as commandes_servies, sum(f.montant_total_ttc) as ca_servi,
           count(*) filter (where f.heure >= 19 or f.heure < 2) as commandes_soir
    from {{ ref('fait_commande') }} f join jours j on j.date_id = f.date_id
    where f.est_servie
    group by f.etablissement_id, j.annee
),
plats as (
    select l.etablissement_id, j.annee, a.nom_article, sum(l.quantite) as quantite,
           row_number() over (partition by l.etablissement_id, j.annee order by sum(l.quantite) desc, a.nom_article) as rang
    from {{ ref('fait_ligne_commande') }} l
    join jours j on j.date_id = l.date_id
    join {{ ref('dim_article') }} a on a.prix_id = l.prix_id
    where l.est_servie
    group by l.etablissement_id, j.annee, a.nom_article
),
tete as (
    select etablissement_id, annee, string_agg(nom_article, ', ' order by rang) as plats_en_tete
    from plats where rang <= 3 group by etablissement_id, annee
),
saison as (
    select c.etablissement_id, c.annee, n.date_debut, n.date_fin, n.jours, c.commandes_servies, c.ca_servi,
           round(c.ca_servi / c.commandes_servies, 3) as panier_moyen,
           round(c.commandes_soir::numeric / c.commandes_servies, 4) as part_soir,
           round(c.commandes_servies::numeric / n.jours, 2) as commandes_par_jour,
           t.plats_en_tete
    from cmd c join nb_jours n on n.annee = c.annee
    left join tete t on t.etablissement_id = c.etablissement_id and t.annee = c.annee
)
select s.*,
       lag(s.annee) over w as annee_precedente, lag(s.ca_servi) over w as ca_precedent,
       lag(s.commandes_servies) over w as commandes_precedentes, lag(s.panier_moyen) over w as panier_precedent,
       lag(s.part_soir) over w as part_soir_precedente, lag(s.commandes_par_jour) over w as commandes_par_jour_precedentes,
       lag(s.plats_en_tete) over w as plats_en_tete_precedents
from saison s
window w as (partition by s.etablissement_id order by s.annee)
