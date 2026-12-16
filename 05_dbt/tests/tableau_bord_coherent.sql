-- Tableau de bord (tâche 10) : sur 30 jours, le chiffre servi et les commandes servies de chaque établissement sont ceux
-- de fait_commande (même source que Power BI), et le parcours K20 ne monte jamais d'une étape à la suivante.
with p as (select date_debut, date_fin from {{ ref('app_tableau_bord_periodes') }} where periode = '30j'),
ref as (
    select f.etablissement_id, coalesce(sum(f.montant_total_ttc), 0) as ca, count(*) as n
    from {{ ref('fait_commande') }} f join {{ ref('dim_date') }} d on d.date_id = f.date_id cross join p
    where f.est_servie and d.date between p.date_debut and p.date_fin group by f.etablissement_id
)
select t.etablissement_id, 'chiffre ou commandes' as probleme
from {{ ref('app_tableau_bord') }} t join ref r using (etablissement_id)
where t.periode = '30j' and (abs(t.ca_servi - r.ca) > 0.001 or t.commandes_servies <> r.n)
union all
select etablissement_id, 'parcours K20'
from {{ ref('app_tableau_bord') }}
where sessions_article > sessions or sessions_panier > sessions_avec_commande_possible or sessions_commande > sessions_panier
