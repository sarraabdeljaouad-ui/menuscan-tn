-- Comptes des gérants pour la sécurité par ligne dynamique de Power BI (phase 9, action A-20).
-- Un compte par établissement, au format des comptes de l'application (gerant.etbXXXX, migration 002),
-- en adresse de connexion : gerant.etbXXXX@menuscan.tn. Power BI compare cette adresse à USERPRINCIPALNAME().
-- Les comptes sont dérivés de dim_etablissement : les données de l'application restent hors de l'entrepôt (D-35).
select
    etablissement_id,
    'gerant.' || lower(etablissement_id) || '@menuscan.tn' as upn
from {{ ref('dim_etablissement') }}
