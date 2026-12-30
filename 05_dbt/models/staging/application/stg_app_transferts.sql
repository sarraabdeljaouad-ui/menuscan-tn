-- Tâche 12 (nouvelles fonctions) : transferts de table faits par le serveur (migration 020).
select
    cast(transfert_id as integer)                  as transfert_id,
    etablissement_id,
    table_source,
    table_cible,
    cast(nb_commandes as integer)                  as nb_commandes,
    cast(date_heure_transfert as timestamp)        as date_heure_transfert,
    _extrait_le
from {{ source('raw', 'application_transferts') }}
