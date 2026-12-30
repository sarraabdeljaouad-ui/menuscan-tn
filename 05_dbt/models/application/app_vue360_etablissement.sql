-- Vue 360 établissement (nouvelles fonctions, écran E1, décision D-57) : une ligne par établissement en service pendant
-- la période, avec les indicateurs K12, K13, K17 et K18 de l'établissement et du parc, calculés comme dans Power BI.
-- Copié dans l'application par 02_oltp/copier_resultats_ml.py (table vue360_etablissement, migration 014).
-- L'application ne recalcule rien (règle R1).
with p as (select * from {{ ref('app_vue360_periode') }}),

etab as (
    -- jours de service de chaque établissement dans la période (mêmes bornes que la mesure K12 de Power BI)
    select e.*, f.prix_mensuel_ht, f.inclut_commande as formule_inclut_commande,
           greatest(p.date_debut, e.date_mise_en_service) as debut_service,
           least(p.date_fin, coalesce(e.date_resiliation, p.date_fin)) as fin_service
    from {{ ref('dim_etablissement') }} e
    cross join p
    left join {{ ref('dim_formule') }} f on f.formule_id = e.formule_actuelle_id
),

en_service as (
    select *, (fin_service - debut_service + 1) * nb_tables as tables_jours
    from etab where fin_service >= debut_service
),

sessions as (
    select s.etablissement_id,
           count(*) as sessions,
           count(*) filter (where f.inclut_commande) as sessions_formule_commande,
           count(*) filter (where f.inclut_commande and s.a_commande) as sessions_avec_commande
    from {{ ref('fait_session') }} s
    cross join p
    left join {{ ref('dim_formule') }} f on f.formule_id = s.formule_id
    where s.debut_session::date between p.date_debut and p.date_fin
    group by s.etablissement_id
),

-- K13 du parc, par formule du jour de la session (dénominateur de K13 dans Power BI)
k13_parc as (
    select s.formule_id,
           count(*) filter (where s.a_commande)::numeric / nullif(count(*), 0) as k13_parc
    from {{ ref('fait_session') }} s
    cross join p
    join {{ ref('dim_formule') }} f on f.formule_id = s.formule_id and f.inclut_commande
    where s.debut_session::date between p.date_debut and p.date_fin
    group by s.formule_id
),

factures as (
    select f.etablissement_id,
           count(*) filter (where f.montant_ttc > 0) as factures_emises,
           count(*) filter (where f.statut_facture = 'payee_en_retard') as factures_payees_retard,
           count(*) filter (where f.statut_facture = 'impayee') as factures_impayees
    from {{ ref('fait_facturation') }} f
    cross join p
    where f.date_emission between p.date_debut and p.date_fin
    group by f.etablissement_id
),

tickets as (
    select t.etablissement_id,
           count(*) as tickets,
           count(*) filter (where t.statut_ticket = 'resolu') as tickets_resolus,
           percentile_cont(0.5) within group (order by t.delai_resolution_heures)
               filter (where t.statut_ticket = 'resolu') as k18_delai_median_h,
           avg(t.note_satisfaction) filter (where t.statut_ticket = 'resolu') as k18_satisfaction
    from {{ ref('fait_ticket_support') }} t
    cross join p
    where t.date_ouverture::date between p.date_debut and p.date_fin
    group by t.etablissement_id
),

parc as (
    select
        (select sum(coalesce(s.sessions, 0)) from en_service e left join sessions s using (etablissement_id))::numeric
            / nullif((select sum(tables_jours) from en_service), 0) as k12_parc,
        (select sum(factures_payees_retard)::numeric / nullif(sum(factures_emises), 0) from factures) as k17_taux_retard_parc,
        (select avg(t.note_satisfaction) from {{ ref('fait_ticket_support') }} t cross join p
          where t.statut_ticket = 'resolu' and t.date_ouverture::date between p.date_debut and p.date_fin) as k18_satisfaction_parc
)

select
    e.etablissement_id, e.nom_etablissement, e.ville, e.formule_actuelle_id, e.formule_actuelle, e.prix_mensuel_ht,
    e.formule_inclut_commande, e.periodicite_facturation, e.date_signature, e.date_mise_en_service, e.nom_canal, e.nb_tables,
    e.statut_etablissement, e.date_resiliation,
    p.date_debut, p.date_fin, p.nb_mois,
    -- K12 sessions par table et par jour de service
    coalesce(s.sessions, 0) as sessions, e.tables_jours,
    round(coalesce(s.sessions, 0)::numeric / nullif(e.tables_jours, 0), 4) as k12_sessions_table_jour,
    round(parc.k12_parc, 4) as k12_parc,
    -- K13 taux de commande : seulement les sessions faites sous une formule avec commande
    coalesce(s.sessions_formule_commande, 0) as sessions_formule_commande,
    round(s.sessions_avec_commande::numeric / nullif(s.sessions_formule_commande, 0), 4) as k13_taux_commande,
    round(k.k13_parc, 4) as k13_parc_formule,
    -- K17 factures
    coalesce(fa.factures_emises, 0) as factures_emises,
    coalesce(fa.factures_payees_retard, 0) as factures_payees_retard,
    coalesce(fa.factures_impayees, 0) as factures_impayees,
    round(fa.factures_payees_retard::numeric / nullif(fa.factures_emises, 0), 4) as k17_taux_retard,
    round(parc.k17_taux_retard_parc, 4) as k17_taux_retard_parc,
    -- K18 support
    coalesce(t.tickets, 0) as tickets, coalesce(t.tickets_resolus, 0) as tickets_resolus,
    round(t.k18_delai_median_h::numeric, 1) as k18_delai_median_h,
    round(t.k18_satisfaction, 2) as k18_satisfaction,
    round(parc.k18_satisfaction_parc, 2) as k18_satisfaction_parc
from en_service e
cross join p
cross join parc
left join sessions s on s.etablissement_id = e.etablissement_id
left join k13_parc k on k.formule_id = e.formule_actuelle_id
left join factures fa on fa.etablissement_id = e.etablissement_id
left join tickets t on t.etablissement_id = e.etablissement_id
