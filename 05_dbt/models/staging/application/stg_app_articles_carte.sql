-- Tâche 10 (nouvelles fonctions) : articles d'une carte saisonnière. Un article rattaché à une carte n'est visible que pendant ses dates.
select
    cast(carte_id as integer)              as carte_id,
    article_id,
    _extrait_le
from {{ source('raw', 'application_articles_carte') }}
