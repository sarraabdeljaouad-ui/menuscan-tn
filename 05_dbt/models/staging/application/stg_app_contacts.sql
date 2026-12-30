-- Nouvelles fonctions (D-63) : journal des contacts du succès client, copié de l'application (instantané complet).
select
    cast(contact_id as integer)            as contact_id,
    etablissement_id,
    cast(date_heure as timestamp)          as date_heure,
    canal,
    cast(joint as boolean)                 as joint,
    suite_donnee,
    transmis_a,
    cast(prochaine_action as date)         as prochaine_action,
    cast(mois_alerte as date)              as mois_alerte,
    cast(probabilite_alerte as numeric(7, 5)) as probabilite_alerte,
    _extrait_le
from {{ source('raw', 'application_contacts') }}
