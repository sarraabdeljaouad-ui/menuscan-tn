# Historique des versions · 08_analyse_ml

## 0.8 (30/12/2026, vérification 4)

- Nouveau notebook `01_eda/02_eda_panne_12_09_2025` : la panne de la plateforme retrouvée dans les données sans la chercher (jour le plus creux de 2025, − 46 % de sessions), heure par heure (aucune session de 10 h à 16 h, environ 97 sessions et 39 commandes manquantes), 23 tickets « bug » ce jour-là (18 % des établissements actifs), 0 ligne en quarantaine DQ-27, écart de résiliation à 6 mois non significatif (test exact de Fisher, p ≈ 0,08). Sorties `EDA02_*`.
- Nouveau notebook `02_data_mining/03_comparaison_verite_terrain` (avis du jury blanc) : élasticité, la vraie valeur est dans l'intervalle pour 6 catégories conclues sur 7 (exception : Crêpes et gaufres, −2,0 publié pour −1,1 simulé) et pour la valeur globale ; associations, 3 simulées sur 14 retrouvées, 0 fausse découverte, et effet du seuil de lift (7 sur 14 et 1 fausse découverte à 1,05). Sorties `DM03_*`.
- `publication.py` : `score_historique` ajoutée aux tables publiées la nuit (le contrôle P8 échouait sur une installation neuve).
- `02_data_mining/01_regles_association` : ordre des plats candidats stable à égalité de ventes (12 lignes sur 749 pouvaient s'inverser d'une exécution à l'autre).
- Les 7 notebooks rejoués le 20/12/2026 : résultats identiques (AUC 0,794, 749 recommandations, 27 alertes, 850 DT de MRR menacé).

## 0.7 (15/12/2026)

- Évolutions 2.2, tâche 13 (amélioration A5) : suivi de la dérive du modèle de résiliation dans `scorer_resiliation.py`. Deux nouvelles tables du schéma `ml` : `suivi_derive` (AUC mois par mois sur la période de test et AUC glissante sur 3 mois, intervalle à 95 % par bootstrap par établissement, statut) et `derive_variables` (PSI de chaque variable du modèle contre l'apprentissage, jusqu'au mois d'arrêté).
- `modeles.py` : `auc_rangs` et `auc_bootstrap_rangs` (AUC par les rangs, sans scikit-learn, pour l'environnement d'Airflow), `suivi_derive`, `statuts_auc` (alerte sous 0,75 deux mois de suite), `psi`, `niveau_psi`, `derive_variables`.
- Contrôles P9 et P10 ; P8 ne suit plus les tables publiées seulement par la chaîne de nuit.
- 21 tests (5 nouveaux : AUC par les rangs égale à scikit-learn, bootstrap identique, statuts, PSI continu et catégoriel).
- Limite : le jeu de données ne contient aucune résiliation en décembre 2026 ; l'AUC du mois de novembre 2026 n'est pas calculable.
- Amélioration A4 (PO-13) : groupe témoin, 20 % des alertes tirées chaque mois (tirage reproductible par empreinte SHA-256), tables `ml.groupe_temoin` et `ml.mesure_temoin`. Mesure sur une campagne simulée (toutes les alertes hors témoin comptées comme appelées) : écart témoin − contactées et intervalle à 95 % par bootstrap par établissement. Contrôle P11. 24 tests (3 nouveaux).
- Amélioration B5 : test A/B de « Souvent pris avec » côté client. Tables tirées en deux groupes (empreinte SHA-256, même tirage que l'application), mesure du taux de prise de la suggestion sur les commandes de 2026 des établissements Pro, campagne simulée, table `ml.mesure_ab`, contrôle P12. `features.lignes_test_ab`. 26 tests (2 nouveaux).
- Tests : 24 après A4 (3 nouveaux sur le groupe témoin), 26 après B5 (2 nouveaux : tirage A/B reproductible et équilibré, mesure de la prise de la suggestion). L'intégration continue en attend 26.

## 0.6 (29/11/2026)

- Documentation (D-48, D-49) : rapports EDA, data mining et modélisation ; fiches modèles résiliation, sensibilité au prix et plats recommandés ; note sur les données personnelles et l'équité ; rapport de qualité des données analytiques. Aucun notebook ni résultat modifié.
- Écart de 46 commandes (version 0.2) expliqué : toutes leurs lignes sont en quarantaine dans l'entrepôt (18 commandes DQ-02, article inconnu ; 28 commandes DQ-05, quantité nulle ou négative). Traitement prévu, pas une erreur de dbt.

## 0.5 (28/11/2026)

- T8.2 : `03_machine_learning/scorer_resiliation.py`, scoring mensuel pour la chaîne Airflow : applique le modèle validé, recalcule les candidats, publie deux tables et lance les contrôles. Scores identiques à ceux des notebooks (vérifié par empreinte).
- Modèle K19 exporté en JSON (`06_exports/modeles/resiliation_modele.json`) par `02_prediction_resiliation`, avec contrôle d'égalité avec scikit-learn : la chaîne n'a besoin ni de scikit-learn ni de fichier pickle.
- `modeles.py` : `exporter_json`, `scorer`, `candidats_commande` (règle partagée par le notebook 03 et le script) ; imports de matplotlib et de scikit-learn déplacés dans les fonctions qui en ont besoin.
- Contrôle P8 : « tables jamais publiées », valable pour une publication partielle.
- Registre : décision J8 du sponsor (D-42).
- 15 tests (1 nouveau : export JSON identique à scikit-learn).

## 0.4 (27/11/2026)

- T7.4 : schéma `ml` (script `00_commun/sql/01_schema_ml.sql`, idempotent) et module `publication.py` (une transaction, journal, 8 contrôles).
- `03_machine_learning/03_evaluation_modeles` : règle des candidats Commande (47), registre des modèles, dossier J8.
- `03_machine_learning/04_publication_resultats` : 6 tables publiées pour Power BI.
- `02_sensibilite_prix` : ligne « Toutes catégories » enregistrée à part (`DM02_elasticite_globale`).
- Power BI (07_powerbi) : 6 tables `ml_…`, TB-4 et TB-8 alimentées, recette R42 à R49.
- 14 tests (2 nouveaux sur `publication.py`).
- Élasticité : tolérances de l'optimiseur resserrées. Avec les réglages par défaut, L-BFGS s'arrêtait trop tôt et le résultat variait selon la version de scipy (-0,687 ici, -0,708 sur le poste Windows) ; il est maintenant stable : -0,698.
- Power BI : les établissements sont désignés par « nom · ville » (403 établissements pour 214 noms ; cinq « Café Ennour »). Le filtre Établissement des pages TB-5 à TB-8 et les tableaux de TB-4 regroupaient les homonymes.

## 0.3 (27/11/2026)

- T7.3 : `02_data_mining/01_regles_association` (EF-12) et `02_sensibilite_prix` (EF-11).
- Module `data_mining.py` : lift ajusté par établissement et test de Poisson ; élasticité par Poisson conditionnelle et bootstrap.
- `features.py` : `lignes_servies`, `versions_prix`, `panel_prix`.
- Run MLflow `retenu_test_2026` : paramètre `variables` ajouté, comme pour les candidats.
- README : procédure pour lancer et arrêter MLflow sous Windows.
- Preuve `04_livrables/machine_learning/P01_MLflow_comparaison_runs.png`.
- 12 tests (3 nouveaux sur `data_mining.py`).

## 0.2 (27/11/2026)

- T7.2 : `03_machine_learning/01_preparation_datasets_ml` (jeu figé et dictionnaire) et `02_prediction_resiliation` (K19).
- Modèle retenu sur la validation 2025 : régression logistique ; AUC 2026 = 0,794 [0,738 ; 0,850] ; J8 atteint en valeur centrale.
- Nouvelle variable `echeance_annuelle` : les résiliations en facturation annuelle tombent toutes juste avant l'échéance.
- Module `modeles.py` : variables, 3 facteurs par établissement, AUC par bootstrap, fiches. MLflow local (`config.experience_mlflow`).
- `features.panel(avec_mois_a_scorer=True)` ajoute décembre 2026, à scorer.
- EDA : libellé « commandes servies avec lignes de détail » (103 385 sur 103 431 ; écart de 46 à vérifier côté dbt).
- 9 tests automatiques (4 nouveaux sur `modeles.py`).

## 0.1 (27/11/2026)

- Arborescence alignée sur celle du projet TuniShop (étape 7), en minuscules comme le reste du dépôt.
- Module commun `00_commun/menuscan_analytics` : config, chargement, temporal_split, features.
- T7.1 : notebook `01_eda/01_eda_global` ; figures et tableaux dans `06_exports`.
- 5 tests automatiques (découpage temporel, fenêtres glissantes sans fuite).
