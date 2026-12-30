# MenuScan TN : 25 questions du jury

> Fiche de préparation à la soutenance (tâche 15 des évolutions 2.2). Une réponse courte par question, avec le chiffre ou le document qui la prouve. Les données sont simulées : chaque réponse le rappelle quand c'est utile.

## Le projet

**1. En une phrase, que fait MenuScan TN ?**
Une startup fictive vend un menu numérique à QR code, avec commande depuis la table, aux cafés et restaurants tunisiens. Le projet construit toute la chaîne data autour : application, entrepôt, tableaux de bord, machine learning, puis retour des résultats dans l'application.

**2. Pourquoi des données simulées ?**
Aucune entreprise ne publie ses commandes et ses résiliations. Le générateur permet de connaître la vérité : plus de 30 000 anomalies injectées et connues, des établissements « décrocheurs » connus. On peut donc mesurer la qualité du nettoyage (99,91 % des anomalies retrouvées) et du modèle. La contrepartie : les résultats prouvent la méthode, pas un marché réel.

**3. Quel problème métier ?**
3,1 % des établissements résilient chaque mois, souvent parce que le QR code est peu utilisé. Le coût d'acquisition varie de 17 DT (parrainage) à 110 DT (salons). Les données sont dispersées dans 124 fichiers. Objectif : suivre le revenu, repérer les départs un mois avant et orienter les dépenses.

**4. Qu'est-ce qui est vraiment de vous ?**
Tout le dépôt : cadrage, générateur, ingestion, modèles dbt, DAG Airflow, rapports Power BI, notebooks ML, application Streamlit et documentation. Les décisions sont tracées dans le registre (94 décisions) et chaque étape a sa note de validation dans `09_recette/`.

## Données et entrepôt

**5. Pourquoi deux bases ?**
`menuscan_app` reçoit les commandes ; `menuscan_dwh` sert à l'analyse. L'analyse ne ralentit pas l'application, et l'application ne recalcule rien : elle lit les indicateurs que l'entrepôt lui copie chaque nuit (D-57).

**6. Pourquoi dbt ?**
Le SQL est versionné, testé et documenté au même endroit. Le build complet compte 410 étapes : modèles, snapshot et tests. La documentation en ligne montre le lignage de chaque table et la description de chaque colonne.

**7. Comment savez-vous que le nettoyage est bon ?**
Par trois preuves. Les 27 contrôles de qualité (DQ-01 à DQ-27) sont à 0 violation. 99,91 % des anomalies injectées sont retrouvées. La couche de référence propre permet de comparer le résultat.

**8. Qu'est-ce qu'une session, et comment la reconstruisez-vous ?**
Une visite du menu après un scan de QR code. On la reconstruit à partir de 1,6 million d'événements de navigation, horloges corrigées : 296 166 sessions. Elle sert de base aux indicateurs d'usage (K12, K13, K20).

**9. Comment une même définition d'indicateur reste-t-elle la même partout ?**
Le référentiel des KPI est la seule source (28 indicateurs). Une page Markdown en est générée, et l'intégration continue échoue si un code cité dans le code n'a pas de fiche (ajout AJ-2).

## Tableaux de bord

**10. Que montre Power BI ?**
Deux rapports et 9 pages. Le rapport Startup s'adresse à la direction : MRR, résiliation, cohortes, acquisition. Le rapport Établissement s'adresse aux gérants : ventes, panier, plats, heures, Ramadan. La recette compte 55 contrôles sur 55 (49 à la clôture, plus 6 comparaisons à l'année précédente le 30/12/2026).

**11. Comment un gérant ne voit-il que son établissement ?**
Par une sécurité par ligne dynamique : la table des comptes de gérants filtre le modèle selon l'identifiant de connexion. Le rôle « Gérant démo » a été testé.

## Machine learning

**12. Comment prédisez-vous la résiliation ?**
Une classification à un mois, apprise sur les mois passés, validée sur 2025 et testée sur 2026. Elle utilise l'usage et sa tendance, les tickets, les retards de paiement, la formule et le canal. AUC 2026 : 0,794 (intervalle 0,738 à 0,850), contre 0,668 pour une règle simple.

**13. Une AUC de 0,794, c'est utile ?**
Oui, si on le traduit en action : les 10 % d'établissements les plus à risque regroupent 48,7 % des résiliations. Le succès client appelle donc une petite liste au lieu de tout le parc. La précision reste faible (14,7 %) : la plupart des appels concernent des établissements qui ne partiraient pas.

**14. Comment éviter que le modèle « triche » ?**
La validation se fait dans le temps : on n'apprend jamais sur l'avenir. Les variables sont calculées à la fin du mois, avant la résiliation. Les contacts du succès client ne deviennent jamais une variable (règle R8).

**15. Et si le modèle se dégrade ?**
L'AUC est recalculée sur une fenêtre glissante de 3 mois : 0,780 fin novembre 2026, au-dessus du seuil de 0,75. La dérive de chaque variable est mesurée chaque mois (PSI). Une revue du modèle est prévue en juillet 2027.

**16. Les appels du succès client servent-ils à quelque chose ?**
On ne peut pas encore le dire. 20 % des alertes, tirées au hasard, forment un groupe témoin qui n'est pas appelé. Sur une campagne simulée sans effet injecté, l'écart est de −0,9 point, avec un intervalle qui contient zéro. La méthode est prête pour de vrais contacts.

**17. Et la sensibilité au prix, les recommandations ?**
L'élasticité est de −0,70 (intervalle −0,89 à −0,48), et un test placebo donne 0,00. Les règles d'association produisent 749 recommandations pour les établissements en formule Pro. Leur effet se mesure par un test A/B par table : pas d'effet mesurable sur des données qui n'en contiennent pas, ce qui est le résultat attendu.

## Application et exploitation

**18. Que voit un gérant dans l'application ?**
Il voit le service en direct, le tableau de bord de la période et le parcours client (K20). Il voit aussi l'ingénierie de menu (K22), les cartes saisonnières avec une suggestion pour le Ramadan, et une prévision d'affluence avec son erreur mesurée.

**19. Comment la démo en ligne reste-t-elle propre ?**
La base Neon est remise à zéro chaque nuit par GitHub Actions. Un contrôle fait échouer le workflow si une table clé est vide, et un badge le montre dans le README. La chaîne Airflow signale ses échecs dans l'application (ajout AJ-1) et, depuis D-93, par Telegram ou e-mail. Un bandeau demande de ne saisir aucune donnée personnelle (ajout AJ-4).

**20. Que feriez-vous avec de vraies données ?**
Je recommencerais par la protection des données : déclaration à l'INPDP, politique de confidentialité, hébergement choisi. Je réentraînerais le modèle et mesurerais l'effet réel des appels et des suggestions avec le groupe témoin et le test A/B. Je garderais la chaîne et les tests tels quels : ils ne dépendent pas des données simulées.

## Questions tirées de l'avis du jury blanc (30/12/2026)

**21. Votre planning prévoyait 20 semaines pour un projet fait en 3. Qu'auriez-vous estimé autrement ?**
Les 20 semaines étaient des échéances maximales (D-29) ; le projet a tourné du 23/11 au 16/12/2026. Le découpage a tenu : les 10 phases ont gardé leur ordre et leurs jalons. C'est l'estimation de durée qui n'a pas été recalée sur le temps réellement disponible. Aujourd'hui, j'estimerais en jours de travail par phase, avec la disponibilité écrite comme hypothèse, et je recalerais le planning après le premier jalon.

**22. Les modèles retrouvent des effets que vous avez injectés. Que prouvent-ils ?**
Ils prouvent la méthode, pas un marché. Comme la vérité est connue, on peut mesurer ce que la chaîne retrouve (99,91 % des anomalies, l'élasticité, les décrocheurs) et ce qu'elle rate. Sur de vraies données, on ne pourrait pas faire cette vérification. Les contrôles servent à éviter les faux résultats : placebo à 0,00 pour l'élasticité, lift ajusté, découpage temporel strict. La comparaison à la vérité du générateur est faite dans `08_analyse_ml/02_data_mining/03_comparaison_verite_terrain` : la vraie élasticité est dans l'intervalle pour la valeur globale et pour 6 catégories conclues sur 7 (pas pour Crêpes et gaufres) ; 3 associations simulées sur 14 sont retrouvées, sans aucune fausse découverte. La méthode est prudente : elle rate des effets faibles plutôt que d'en inventer.

**23. Écrivez et expliquez une mesure DAX à la main.**
Le panier moyen de l'année précédente :
`K14 Panier moyen A-1 = CALCULATE ( [K14 Panier moyen], SAMEPERIODLASTYEAR ( dim_date[date] ) )`.
`CALCULATE` recalcule la mesure dans un autre contexte de filtre ; `SAMEPERIODLASTYEAR` décale d'un an les dates filtrées. Cela marche parce que `dim_date` est marquée comme table de dates : le filtre sur l'année est remplacé, et non croisé. Le script ne fait que recopier ces formules dans le projet PBIP ; chacune est écrite et contrôlée par la page Recette (R53 : 23,85 DT, calculé aussi en SQL).

**24. Comment passeriez-vous la chaîne en production ?**
PostgreSQL géré (comme Neon pour la démo), Airflow sur un petit serveur ou un service géré, secrets dans un coffre et non dans `.env`, alerte Telegram ou e-mail déjà prête (D-93). L'intégration continue rejoue déjà toute la chaîne sur une base neuve à chaque modification : elle servirait de porte avant chaque mise en production.

**25. Les tableaux de bord et l'application ont-ils été validés par de vrais utilisateurs ?**
Non, c'est la principale limite. Un audit d'accessibilité (WCAG 2.1 AA, 15 écrans) a été fait le 30/12/2026, et un protocole de test de 30 minutes par rôle est prêt (`09_recette/12-Verification 4/LISEZMOI.md`).

## Où trouver les preuves

| Sujet | Document |
|---|---|
| Décisions | `00_cadrage/2-Organisation et pilotage/2-Registre de suivi et de gouvernance.docx` |
| Indicateurs | `docs/2-Guides techniques/Dictionnaire des KPI.md` |
| Entrepôt | Documentation dbt en ligne ; `00_cadrage/5-Conception technique/5-Dictionnaire de l'entrepot.xlsx` |
| Validation | `09_recette/` (notes de validation, cahiers de recette, preuves) |
| Données personnelles | `docs/3-Exploitation/Protection des donnees.md` |
