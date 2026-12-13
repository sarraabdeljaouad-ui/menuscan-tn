-- Période des indicateurs de la Vue 360 établissement (évolutions 2.2) : les N derniers mois complets jusqu'à la date
-- d'arrêté des données. N = var vue360_mois (6 par défaut). Une seule ligne, réutilisée par les trois modèles de la vue.
select
    (date_trunc('month', '{{ var("date_arrete") }}'::date)
        - interval '{{ var("vue360_mois") - 1 }} months')::date as date_debut,
    '{{ var("date_arrete") }}'::date as date_fin,
    {{ var("vue360_mois") }} as nb_mois
