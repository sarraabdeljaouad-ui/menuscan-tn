-- Nouvelles fonctions (D-63) : coût de revient saisi par le gérant, copié de l'application. Un coût par article (le dernier).
-- L'ingénierie de menu (tâche 8, D-62 et D-67) l'utilise ; sans coût saisi, l'article est « sans coût ».
select
    article_id,
    cast(cout_revient as numeric(10, 3))   as cout_revient,
    cast(date_maj_cout as date)            as date_maj_cout,
    _extrait_le
from {{ source('raw', 'application_couts_revient') }}
