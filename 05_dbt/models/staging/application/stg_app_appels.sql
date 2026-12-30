-- Nouvelles fonctions (D-63) : appels des clients faits dans l'application et leur prise en charge.
-- Le délai de prise en charge sert au tableau de bord (D-60) ; il n'y a volontairement aucun identifiant de serveur.
select
    cast(appel_id as integer)              as appel_id,
    etablissement_id,
    table_id,
    session_id,
    motif,
    mode_souhaite,
    cast(date_heure_appel as timestamp)    as date_heure_appel,
    cast(date_heure_prise as timestamp)    as date_heure_prise,
    round(extract(epoch from cast(date_heure_prise as timestamp) - cast(date_heure_appel as timestamp)) / 60.0, 2)
                                           as delai_prise_min,
    _extrait_le
from {{ source('raw', 'application_appels') }}
