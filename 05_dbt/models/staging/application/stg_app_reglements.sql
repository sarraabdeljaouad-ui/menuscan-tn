-- Tâche 12 (nouvelles fonctions) : règlements partagés d'une addition (migration 020). Une ligne par commande réglée
-- par un encaissement, et par ligne de commande pour un partage par article. commandes.mode_reglement reste le mode principal.
select
    cast(reglement_id as integer)                  as reglement_id,
    encaissement_id,
    partage_id,
    cast(libere_table as boolean)                  as libere_table,
    etablissement_id,
    table_id,
    commande_id,
    nullif(ligne_id, '')                           as ligne_id,
    cast(nullif(quantite, '') as integer)          as quantite,
    cast(montant as numeric(10,3))                 as montant,
    mode_reglement,
    partage,
    cast(nullif(part_numero, '') as integer)       as part_numero,
    cast(nullif(parts_total, '') as integer)       as parts_total,
    cast(date_heure_reglement as timestamp)        as date_heure_reglement,
    _extrait_le
from {{ source('raw', 'application_reglements') }}
