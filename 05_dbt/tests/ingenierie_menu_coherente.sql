-- Ingénierie de menu (nouvelles fonctions) : un article est classé si et seulement s'il a été servi et a un coût ;
-- chaque établissement classé a au moins un plat populaire (la moyenne est forcément atteinte par au moins un plat).
select etablissement_id, 'classe incohérente' as probleme
from {{ ref('app_ingenierie_menu') }}
where (classe is not null) <> (quantite > 0 and statut_cout <> 'sans coût' and jours_disponibles > 0)
union all
select etablissement_id, 'aucun plat populaire'
from {{ ref('app_ingenierie_menu') }}
where classe is not null
group by etablissement_id
having count(*) filter (where classe in ('Vedette', 'Cheval de labour')) = 0
