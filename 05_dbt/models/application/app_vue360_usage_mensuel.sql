-- Vue 360 établissement (nouvelles fonctions, écran E1) : usage du menu mois par mois sur la période, un établissement x un mois.
-- Les mois sans session sont présents avec 0 (graphique sans trou). La somme des sessions est égale aux sessions
-- de app_vue360_etablissement (test vue360_usage_coherent, règle R1).
with p as (select * from {{ ref('app_vue360_periode') }}),

mois as (
    select generate_series(p.date_debut, p.date_fin, interval '1 month')::date as mois from p
),

sessions as (
    select s.etablissement_id, date_trunc('month', s.debut_session)::date as mois,
           count(*) as sessions, count(*) filter (where s.a_commande) as sessions_avec_commande
    from {{ ref('fait_session') }} s
    cross join p
    where s.debut_session::date between p.date_debut and p.date_fin
    group by 1, 2
)

select e.etablissement_id, m.mois,
       coalesce(s.sessions, 0) as sessions,
       coalesce(s.sessions_avec_commande, 0) as sessions_avec_commande
from {{ ref('app_vue360_etablissement') }} e
cross join mois m
left join sessions s on s.etablissement_id = e.etablissement_id and s.mois = m.mois
