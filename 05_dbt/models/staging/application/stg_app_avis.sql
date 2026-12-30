-- Nouvelles fonctions (D-63) : note de 1 à 5 laissée par le client après le service (sans le commentaire libre).
select
    commande_id,
    etablissement_id,
    table_id,
    cast(note as smallint)                 as note,
    cast(date_heure as timestamp)          as date_heure,
    _extrait_le
from {{ source('raw', 'application_avis') }}
