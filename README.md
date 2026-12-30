# MenuScan TN : projet data et BI de bout en bout

[![Intégration continue](https://github.com/sarraabdeljaouad-ui/menuscan-tn/actions/workflows/integration_continue.yml/badge.svg)](https://github.com/sarraabdeljaouad-ui/menuscan-tn/actions/workflows/integration_continue.yml) [![Remise à zéro de la démo](https://github.com/sarraabdeljaouad-ui/menuscan-tn/actions/workflows/demo_remise_a_zero.yml/badge.svg)](https://github.com/sarraabdeljaouad-ui/menuscan-tn/actions/workflows/demo_remise_a_zero.yml)

Projet de portfolio conçu et conduit par **Sarra Abdeljaouad** avec l'aide d'un assistant IA : une chaîne data complète, de la donnée brute aux tableaux de bord et au machine learning, pour une startup tunisienne fictive qui vend un **menu numérique à QR code** avec **commande depuis la table** aux cafés et restaurants.

> Données fictives : MenuScan TN est une entreprise simulée. Toutes les données viennent d'un générateur Python décrit dans ce dépôt.

**Essayer l'application :** [côté client](https://menuscan-tn-client.streamlit.app) (choisir un établissement, commander) · [côté équipe](https://menuscan-tn-equipe.streamlit.app) (gérant, serveur, succès client : entrée en un clic par rôle sur la page de connexion). Jeu de démonstration de 20 établissements, base remise à zéro chaque nuit ([détails](02_oltp/demo_en_ligne/README.md)). Démonstration publique : n'y saisissez aucune donnée personnelle réelle ([protection des données](docs/3-Exploitation/Protection%20des%20donnees.md)).

**Démonstration en ligne :** [site du projet](https://sarraabdeljaouad-ui.github.io/menuscan-tn/) (captures, architecture, résultats) · [documentation dbt](https://sarraabdeljaouad-ui.github.io/menuscan-tn/dbt/index.html) (modèles, tests, lignage) · [synthèse en une page (PDF)](docs/1-Presentation%20du%20projet/MenuScan_Synthese.pdf) · [résumé des 10 phases (PDF, 1 page)](docs/1-Presentation%20du%20projet/MenuScan_Resume.pdf) · [rapport de projet (PDF, 20 pages)](docs/1-Presentation%20du%20projet/MenuScan_Rapport_Projet.pdf) · [explication détaillée du projet global (PDF, 22 pages, avec captures)](docs/1-Presentation%20du%20projet/MenuScan%20TN%20-%20Explication%20detaillee%20du%20projet%20global.pdf)

![Une commande, du client au gérant : le client commande depuis la table, le gérant l'accepte, la prépare et la sert, le suivi du client se met à jour](docs/assets/menuscan_commande.gif)

*Une commande de bout en bout : à gauche le téléphone du client, à droite l'espace du gérant (données fictives).*

## Le problème métier

MenuScan TN vend un abonnement (15, 35 ou 60 DT HT par mois) à 403 établissements signés entre 2024 et 2026. Fin 2026, son revenu récurrent mensuel atteint 8 510 DT HT, mais :

- **3,1 %** des établissements résilient chaque mois, souvent parce que le QR code est peu utilisé ;
- le coût d'acquisition d'un client varie de **17 DT** (parrainage) à **110 DT** (salons) ;
- les données d'usage, de facturation et de marketing sont dispersées dans 124 fichiers, avec plus de 30 000 anomalies.

Le projet construit un système de pilotage fiable : suivre le revenu, détecter les établissements sur le point de partir et orienter les dépenses vers les canaux les plus rentables.

## Architecture

```mermaid
flowchart LR
    A[Application Streamlit<br/>menu QR et commande] --> B[(PostgreSQL<br/>menuscan_app)]
    S[Sources brutes<br/>CSV, JSON, journaux de tracking] --> I[Ingestion Python]
    I --> R[(PostgreSQL menuscan_dwh<br/>schéma raw)]
    R --> D[dbt<br/>staging, intermediate, marts]
    D --> P[Power BI<br/>rapports Startup et Établissement]
    D --> M[ML Python + MLflow<br/>résiliation, prix, recommandations]
    M --> A
    D -->|"indicateurs copiés (D-57)"| A
    B -.->|"tables de l'application (D-63)"| R
    O[Airflow + Docker Compose] -.orchestre.-> I & D & M
```

## En images

| Espace du gérant | Espace Succès client |
|---|---|
| ![Tableau de bord du gérant : bandeau en direct, chiffres de la période, parcours client K20, affluence par heure](docs/assets/captures/tableau_bord.jpg) | ![Établissements à risque : score de résiliation du mois suivant, évolution, groupe témoin](docs/assets/captures/risques.jpg) |
| **Tableau de bord** : service en direct, chiffres de la période, parcours client (K20), affluence par heure, prévision de la semaine | **Établissements à risque** : probabilité de résiliation le mois suivant et ses facteurs |
| ![Ingénierie de menu : chaque plat classé selon sa popularité et sa marge](docs/assets/captures/ingenierie_menu.jpg) | ![Vue 360 d'un établissement : risque, usage, facturation, support et historique](docs/assets/captures/vue360.jpg) |
| **Ingénierie de menu** : vedettes, chevaux de labour, énigmes, poids morts (K22) | **Vue 360** : tout ce qu'il faut savoir avant d'appeler un gérant |
| ![Menu client sur téléphone](docs/assets/captures/client_menu.jpg) | ![Pilotage ML : registre des modèles, AUC glissante, dérive des variables](docs/assets/captures/pilotage_ml.jpg) |
| **Menu client** : en français ou en arabe, commande depuis la table | **Pilotage ML** : performance des modèles, dérive, fraîcheur des copies |

Les deux rapports Power BI (9 pages) sont exportés en PDF : [rapport Startup](docs/1-Presentation%20du%20projet/MenuScan_PowerBI_Startup.pdf) et [rapport Établissement](docs/1-Presentation%20du%20projet/MenuScan_PowerBI_Etablissement.pdf).

## Pile technique

| Couche | Outils |
|---|---|
| Application | Streamlit, Python (qrcode) |
| Bases de données | PostgreSQL dans Docker |
| Données | Générateur Python (pandas, NumPy) |
| Transformations et qualité | dbt Core (modèles, tests, snapshots, documentation) |
| Orchestration | Airflow, Docker Compose |
| Tableaux de bord | Power BI Desktop, format PBIP (sécurité par ligne dynamique) |
| Analyse et ML | Python, scikit-learn, statsmodels, mlxtend, MLflow |

## Résultats clés

| Sujet | Résultat |
|---|---|
| Entrepôt | 410 étapes dbt au vert (modèles, snapshot, tests) ; contrôles de qualité DQ-01 à DQ-27 à 0 violation ; 99,91 % des anomalies injectées retrouvées |
| Orchestration | Chaîne Airflow de 9 tâches, des sources jusqu'à l'application ; un échec est signalé dans l'application (nouvelles fonctions) |
| Tableaux de bord | 2 rapports, 9 pages, 230 mesures dont la comparaison à l'année précédente des KPI ; recette de 55 contrôles sur 55 (49 à la clôture, 6 ajoutés lors des contrôles finaux) ; chaque gérant ne voit que son établissement |
| Risque de résiliation | AUC 0,794 sur 2026 (intervalle 0,738 à 0,850), contre 0,668 pour une règle simple ; les 10 % d'alertes repèrent 48,7 % des résiliations |
| Sensibilité au prix | Élasticité −0,70 (intervalle −0,89 à −0,48), test placebo à 0,00 |
| Plats associés | 749 recommandations pour 45 des 55 établissements en formule Pro |
| Suivi du modèle (nouvelles fonctions) | AUC glissante sur 3 mois : 0,780 fin novembre 2026, au-dessus du seuil de 0,75 ; dérive des variables mesurée chaque mois (PSI) |
| Prévision d'affluence (nouvelles fonctions) | Erreur moyenne de 1,1 commande par jour pour le café de référence, contre 1,6 pour « comme la semaine dernière » ; meilleure que cette règle pour 68 à 83 % des établissements selon le jour du calcul (médiane 79 %, 59 calculs de novembre et décembre 2026) |

Ces chiffres valent pour des données simulées : ils montrent que la méthode fonctionne, pas ce que donnerait un vrai marché. Le détail et les réserves sont dans les notes de validation (`09_recette/`).

## Pistes pour l'entreprise

Trois lectures des indicateurs, à vérifier sur de vraies données avant d'agir (le détail de chaque indicateur est dans le [dictionnaire des KPI](docs/2-Guides%20techniques/Dictionnaire%20des%20KPI.md)) :

- **Parcours en salle (K20)** : en formule Commande, 86,6 % des sessions consultent un plat, 68,0 % remplissent un panier et 60,0 % commandent. La plus grosse perte est entre la consultation et le panier : c'est là que des photos, des prix plus lisibles ou des plats mis en avant peuvent jouer.
- **Ingénierie de menu (K22)** : en 2026, 23,9 % des couples établissement-plat sont des « poids morts » (peu commandés et peu rentables) et 21,4 % des « énigmes » (rentables mais peu commandés). Le gérant voit lesquels dans l'application, avec la marge et l'historique.
- **Ramadan (K23)** : 91,8 % des commandes sont passées après 19 h pendant le Ramadan, contre 33,3 % le reste de l'année. L'application propose une carte du soir aux établissements concernés ; le gérant en fixe les dates.

## Avancement

| Phase | Contenu | Statut |
|---|---|---|
| 0. Cadrage | Dossier de cadrage, pilotage, analyse des sources, gouvernance des données, recette | Terminée (validée sans réserve le 24/11/2026) |
| 1. Environnement et application | Docker, base applicative, applications client et équipe, QR codes ; extensions (lots 0 à 3 : service en salle, gestion du menu et des tables, avis, clôture de la journée) | Terminée (validée le 24/11/2026 ; extensions validées le 25/11/2026) |
| 2. Données | Reproductibilité du générateur, jeu public, jeu de démonstration | Terminée (25/11/2026) |
| 3. Ingestion | Chargement des 124 fichiers bruts, contrôle des volumes | Terminée (validée le 25/11/2026) |
| 4. Entrepôt dbt | Nettoyage, sessions, modèle en étoile, tests | Terminée (validée le 25/11/2026 : DQ-01 à DQ-27 à 0 violation, 99,91 % des anomalies retrouvées) |
| 5. Orchestration | DAG Airflow | Terminée (validée le 26/11/2026 : chaîne quotidienne à minuit, 36 mois rejoués, bases identiques) |
| 6. Tableaux de bord | Modèle Power BI partagé, rapports Startup et Établissement (9 pages), sécurité par ligne | Terminée (validée le 27/11/2026 : recette 41 contrôles sur 41, rôle Gérant démo testé) |
| 7. Analyse et ML | Résiliation, sensibilité au prix, recommandations | Terminée (jalon J8 validé avec réserve le 28/11/2026 : AUC 2026 = 0,794, recette 49 contrôles sur 49) |
| 8. Retour dans l'application | Scores et recommandations affichés | Terminée (validée le 28/11/2026 : espaces MenuScan et gérant, chaîne Airflow de 7 tâches jusqu'à l'application) |
| 9. Recette et mise en valeur | Sécurité par ligne dynamique, générateur publié, site de démonstration et documentation dbt, synthèse, procédure de contact, PV final | Terminée (projet clos le 29/11/2026 au COPIL n° 3 : 11 jalons atteints, de J0 à J10, chaîne nocturne en 3 min 24) |
| Mise en ligne | Application en ligne (Streamlit Cloud, base Neon remise à zéro chaque nuit), mode de paiement annoncé, suivi de l'addition, page de remerciement, connexion en un clic, arabe de droite à gauche, affluence par heure | En ligne depuis le 30/11/2026 (Publication du 02/12/2026 du 02/12/2026 ; décisions D-51 à D-54) |
| Nouvelles fonctions | Vue 360 et suivi des établissements à risque, ingénierie de menu, tableau de bord du gérant, cartes saisonnières, suivi des modèles (dérive, groupe témoin, test A/B), prévision d'affluence, alerte en cas d'échec, dictionnaire des KPI, documentation dbt, protection des données | Publication du 16/12/2026 du 16/12/2026 (jalons 1 à 6 validés, nouvelles fonctions closes ; décisions D-55 à D-92) |

## Données

- **Dans ce dépôt :** le jeu de démonstration (20 établissements sur 6 mois, au format Parquet) dans `03_generateur/demo_data/`, et le code du générateur dans `03_generateur/generateur/`, publié à la clôture (décision D-30).
- **Jeu complet :** 403 établissements, 296 166 sessions, 1,6 million d'événements, 106 682 commandes, de 2024 à 2026. Il est disponible en téléchargement dans la page Releases du dépôt (fichier ZIP).
- Le générateur recrée le jeu complet à l'identique (relances vérifiées le 25/11/2026, note MS-DATA-NV2-001, et le 28/11/2026 dans le dépôt).

## Démarrage rapide

```bash
git clone https://github.com/sarraabdeljaouad-ui/menuscan-tn.git
cd menuscan-tn
python -m venv .venv
.venv\Scripts\activate          # Windows (macOS ou Linux : source .venv/bin/activate)
pip install -r requirements.txt
docker compose up -d            # démarre PostgreSQL
```

Le détail est dans [docs/2-Guides techniques/Installation du poste de travail.md](docs/2-Guides%20techniques/Installation%20du%20poste%20de%20travail.md).

## Présentation détaillée

L'entreprise, les données, les dix phases et les outils sont expliqués dans [docs/1-Presentation du projet/Presentation du projet.md](docs/1-Presentation%20du%20projet/Presentation%20du%20projet.md). Pour découvrir tout le projet sans le connaître, avec des captures à chaque étape et un glossaire : [explication détaillée du projet global (PDF)](docs/1-Presentation%20du%20projet/MenuScan%20TN%20-%20Explication%20detaillee%20du%20projet%20global.pdf). Les questions qu'un jury ou un recruteur peut poser, avec leurs réponses et leurs preuves : [Questions du jury](docs/1-Presentation%20du%20projet/Questions%20du%20jury.md).

## Arborescence

Voir [docs/2-Guides techniques/Arborescence du depot.md](docs/2-Guides%20techniques/Arborescence%20du%20depot.md). Conventions de nommage et de codage : [docs/2-Guides techniques/Conventions de nommage et de codage.md](docs/2-Guides%20techniques/Conventions%20de%20nommage%20et%20de%20codage.md). Définition, grain et emplacement de chaque indicateur : [docs/2-Guides techniques/Dictionnaire des KPI.md](docs/2-Guides%20techniques/Dictionnaire%20des%20KPI.md).

## Autres projets

- **TuniShop** : projet data et BI e-commerce de bout en bout (SQL Server, SSIS, SSAS, Power BI, Tableau, Python) : [dépôt GitHub](https://github.com/sarraabdeljaouad-ui/tunishop-projet-data-bi)

## Auteure

Sarra Abdeljaouad : [LinkedIn](https://www.linkedin.com/in/sarra-abdeljaouad-927282451/)

## Licence

Code sous licence MIT. Données fictives, libres d'usage pour la formation et les portfolios.
