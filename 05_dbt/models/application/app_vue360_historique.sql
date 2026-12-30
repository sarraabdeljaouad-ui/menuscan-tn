-- Vue 360 établissement (nouvelles fonctions, écran E1) : historique de la relation avec chaque établissement, toutes dates
-- jusqu'à l'arrêté. Un événement par ligne : signature, changement de formule, facture payée en retard ou impayée,
-- ticket de support, résiliation. Le journal des contacts, lui, est lu en direct dans l'application (migration 013).
with p as (select * from {{ ref('app_vue360_periode') }}),
etabs as (select etablissement_id from {{ ref('app_vue360_etablissement') }}),

evenements as (
    select e.etablissement_id, e.date_signature as date_evenement, 'signature' as type_evenement,
           'Signature · canal : ' || e.nom_canal as libelle, false as alerte
    from {{ ref('dim_etablissement') }} e

    union all
    -- montée ou descente de formule (mouvements expansion et contraction du MRR, décision D-33)
    select m.etablissement_id, m.mois, 'formule',
           'Passage ' || fp.nom_formule || ' → ' || f.nom_formule,
           m.mouvement = 'contraction'
    from {{ ref('fait_abonnement_mensuel') }} m
    join {{ ref('dim_formule') }} f on f.formule_id = m.formule_id
    left join lateral (
        select formule_id from {{ ref('fait_abonnement_mensuel') }} x
        where x.etablissement_id = m.etablissement_id and x.mois < m.mois and x.formule_id is not null
        order by x.mois desc limit 1
    ) prec on true
    left join {{ ref('dim_formule') }} fp on fp.formule_id = prec.formule_id
    where m.mouvement in ('expansion', 'contraction')

    union all
    select f.etablissement_id, f.date_emission, 'facture',
           case when f.statut_facture = 'impayee'
                then 'Facture impayée · ' || replace(to_char(f.montant_ttc, 'FM999990.000'), '.', ',') || ' DT TTC'
                else 'Facture payée avec ' || f.jours_retard || ' jour' || case when f.jours_retard > 1 then 's' else '' end
                     || ' de retard' end,
           true
    from {{ ref('fait_facturation') }} f
    where f.statut_facture in ('payee_en_retard', 'impayee')

    union all
    select t.etablissement_id, t.date_ouverture::date, 'ticket',
           'Ticket ' || case t.categorie when 'modification_menu' then 'modification du menu'
                                   when 'demande_fonctionnalite' then 'demande de fonctionnalité'
                                   when 'bug_application' then 'bug de l''application'
                                   when 'impression_qr' then 'impression des QR codes'
                                   else replace(t.categorie, '_', ' ') end
               || case when t.statut_ticket = 'resolu'
                       then ' · résolu en ' || replace(round(t.delai_resolution_heures, 0)::text, '.', ',') || ' h'
                            || coalesce(' · note ' || t.note_satisfaction || '/5', '')
                       else ' · ' || replace(t.statut_ticket, '_', ' ') end,
           coalesce(t.note_satisfaction <= 2, false) or t.statut_ticket <> 'resolu'
    from {{ ref('fait_ticket_support') }} t

    union all
    select e.etablissement_id, e.date_resiliation, 'resiliation',
           'Résiliation' || coalesce(' · ' || case e.motif_resiliation
                when 'peu_utilise_par_les_clients' then 'peu utilisé par les clients'
                when 'prix_trop_eleve' then 'prix trop élevé'
                when 'changement_proprietaire' then 'changement de propriétaire'
                when 'fermeture_etablissement' then 'fermeture de l''établissement'
                when 'passage_concurrent' then 'passage à un concurrent'
                else replace(e.motif_resiliation, '_', ' ') end, ''), true
    from {{ ref('dim_etablissement') }} e
    where e.date_resiliation is not null
)

select v.etablissement_id, v.date_evenement, v.type_evenement, v.libelle, v.alerte
from evenements v
join etabs using (etablissement_id)
cross join p
where v.date_evenement is not null and v.date_evenement <= p.date_fin
