-- Période des indicateurs de la Vue 360 établissement (nouvelles fonctions) : les N derniers mois complets, le dernier
-- étant le mois précédant la veille du calcul (macro date_fin_analyse, tâche 12 bis), sans dépasser la date d'arrêté.
-- Un mois en cours n'est jamais montré : il ferait croire à une baisse d'usage. N = var vue360_mois (6 par défaut).
-- Une seule ligne, réutilisée par les trois modèles de la vue.
with fin as (
    select (date_trunc('month', {{ date_fin_analyse() }} + 1) - interval '1 day')::date as fin_mois_complet
)
select
    (date_trunc('month', fin_mois_complet) - interval '{{ var("vue360_mois") - 1 }} months')::date as date_debut,
    fin_mois_complet as date_fin,
    {{ var("vue360_mois") }} as nb_mois
from fin
