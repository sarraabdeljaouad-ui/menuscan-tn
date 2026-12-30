-- Nouvelles fonctions (D-63) : article indisponible pour une journée (rupture), copié de l'application.
select
    article_id,
    cast(jour as date)                     as jour,
    cast(date_heure as timestamp)          as date_heure_signalement,
    _extrait_le
from {{ source('raw', 'application_ruptures') }}
