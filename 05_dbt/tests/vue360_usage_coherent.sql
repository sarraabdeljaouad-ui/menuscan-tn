-- Règle R1 (nouvelles fonctions) : les sessions du graphique d'usage de la Vue 360 sont celles qui calculent le K12.
-- Aucun établissement ne doit avoir un total mensuel différent du total de la période.
select e.etablissement_id, e.sessions, sum(u.sessions) as sessions_mensuelles
from {{ ref('app_vue360_etablissement') }} e
join {{ ref('app_vue360_usage_mensuel') }} u using (etablissement_id)
group by e.etablissement_id, e.sessions
having e.sessions <> sum(u.sessions)
