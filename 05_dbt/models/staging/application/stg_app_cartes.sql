-- Tâche 10 (nouvelles fonctions) : cartes saisonnières programmées par le gérant (dates saisies, jamais calculées : D-69).
select
    cast(carte_id as integer)              as carte_id,
    etablissement_id,
    nom,
    cast(date_debut as date)               as date_debut,
    cast(date_fin as date)                 as date_fin,
    _extrait_le
from {{ source('raw', 'application_cartes') }}
