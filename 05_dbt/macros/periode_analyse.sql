{#- Nouvelles fonctions, tâche 10 : dernier jour des périodes glissantes de l'application (tableau de bord, ingénierie de menu).
    La veille du calcul (le calcul tourne chaque nuit), sans dépasser la dernière date des données simulées (date_arrete).
    Évite d'afficher une période qui finit après aujourd'hui tant que le jeu simulé couvre des dates futures. -#}
{% macro date_fin_analyse() -%}
least(current_date - 1, '{{ var("date_arrete") }}'::date)
{%- endmacro %}
