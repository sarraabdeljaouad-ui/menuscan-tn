-- Suggestion de carte tirée de K23 (nouvelles fonctions, amélioration C2) : pour chaque établissement dont la part des
-- commandes du soir (19 h à 2 h, comme K23) monte d'au moins 20 points pendant le dernier Ramadan des données par rapport
-- aux autres jours de la même année, les 8 plats les plus servis le soir pendant ce Ramadan. Le gérant choisit lui-même
-- les dates de la carte (D-69) : rien n'est programmé automatiquement. Une ligne par plat suggéré.
with arrete as (select {{ date_fin_analyse() }} as d),
dernier as (
    select max(annee) as annee from {{ ref('dim_date') }}, arrete a where est_ramadan and date <= a.d
),
jours as (
    select d.date_id, d.est_ramadan from {{ ref('dim_date') }} d, arrete a, dernier r
    where d.annee = r.annee and d.date <= a.d
),
parts as (
    select f.etablissement_id,
           count(*) filter (where j.est_ramadan) as commandes_ramadan,
           count(*) filter (where j.est_ramadan and (f.heure >= 19 or f.heure < 2))::numeric
               / nullif(count(*) filter (where j.est_ramadan), 0) as part_soir_ramadan,
           count(*) filter (where not j.est_ramadan and (f.heure >= 19 or f.heure < 2))::numeric
               / nullif(count(*) filter (where not j.est_ramadan), 0) as part_soir_hors
    from {{ ref('fait_commande') }} f join jours j on j.date_id = f.date_id
    where f.est_servie
    group by f.etablissement_id
),
eligibles as (
    select * from parts
    where commandes_ramadan >= 20 and part_soir_ramadan - part_soir_hors >= {{ var("suggestion_carte_ecart") }}
),
plats as (
    select l.etablissement_id, a.article_id, a.nom_article, a.nom_categorie, sum(l.quantite) as quantite_soir,
           row_number() over (partition by l.etablissement_id order by sum(l.quantite) desc, a.nom_article) as rang
    from {{ ref('fait_ligne_commande') }} l
    join jours j on j.date_id = l.date_id and j.est_ramadan
    join {{ ref('dim_article') }} a on a.prix_id = l.prix_id
    where l.est_servie and (l.heure >= 19 or l.heure < 2) and a.statut_article = 'propose'
      and l.etablissement_id in (select etablissement_id from eligibles)
    group by l.etablissement_id, a.article_id, a.nom_article, a.nom_categorie
)
select p.etablissement_id, (select annee from dernier) as annee_ramadan, p.rang, p.article_id, p.nom_article, p.nom_categorie,
       p.quantite_soir, e.commandes_ramadan, round(e.part_soir_ramadan, 4) as part_soir_ramadan,
       round(e.part_soir_hors, 4) as part_soir_hors
from plats p join eligibles e using (etablissement_id)
where p.rang <= 8
