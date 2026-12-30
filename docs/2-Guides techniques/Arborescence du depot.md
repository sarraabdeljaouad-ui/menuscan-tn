# Arborescence du dépôt

**Référence :** MS-DATA-ARB-001 · **Version :** 1.6 · **Date :** 05/12/2026 · **Auteure :** Sarra Abdeljaouad

Le dépôt `menuscan-tn` suit les phases du projet : un dossier numéroté par phase, dans l'ordre de réalisation. Toutes les phases sont terminées (clôture le 29/11/2026) ; la version 2 ajoute la démonstration en ligne.

## Vue d'ensemble

```
menuscan-tn/
├── README.md                     ← présentation du projet (page d'accueil GitHub)
├── LICENSE                       ← licence MIT
├── .gitignore                    ← fichiers exclus du dépôt
├── requirements.txt              ← bibliothèques Python
├── docker-compose.yml            ← PostgreSQL, puis Airflow (phase 5)
├── .env.example                  ← modèle des variables d'environnement (sans mot de passe réel)
├── .github/workflows/            ← intégration continue et remise à zéro nocturne de la démonstration en ligne
├── outils/                       ← scripts d'appoint
│   ├── verifier_poste.py         (vérification du poste de travail, réserve RV-02)
│   ├── scenario_service.py, scenario_cout_ancien.py  (scénarios de test de l'application, version 2.2)
│   ├── signaler_echec.py         (alerte d'échec de la chaîne Airflow, ajout AJ-1)
│   └── dictionnaire_kpi.py       (génère et contrôle le dictionnaire des KPI, ajout AJ-2)
│
├── 00_cadrage/                   ← phase 0
│   ├── 1-Cadrage et besoins métier/        (6 documents Word)
│   ├── 2-Organisation et pilotage/         (plan de management, registre, classeur, demandes de changement, temps passé reconstitué)
│   ├── 3-Analyse des données sources/      (notebook, cartographie, audit, plan d'intégration)
│   ├── 4-Gouvernance des données/          (référentiel, qualité, modélisation, modèles)
│   ├── 5-Conception technique/             (architecture, entrepôt, ingestion, mapping, maquettes, data science, spécification et maquettes des nouvelles fonctions)
│   └── 6-Validation de la phase 0/         (recette, rapport, PV)
│
├── 01_application/               ← phase 1 : deux applications Streamlit
│   ├── commun/                   (db.py, theme.py : accès aux données et thème partagés)
│   ├── client/                   (application client ouverte par QR code, port 8501)
│   ├── equipe/                   (application équipe avec connexion gérant et serveur, port 8502)
│   ├── qr/                       (generer_qr.py ; sortie/ exclu de Git)
│   └── README.md
│
├── 02_oltp/                      ← phase 1 : base applicative
│   ├── schema_postgres.sql
│   ├── charger_base_app.py
│   ├── migrations/               (évolutions du modèle : 001 parcours de commande, 002 comptes de l'équipe, 003 état conservé après actualisation, 004 service en salle, 005 gestion du menu, 006 gestion des tables, 007 fiche article, 008 avis, 009 coût de revient, 010 résultats ML, 011 registre des modèles, 012 mode de paiement annoncé)
│   ├── controles_qualite.sql
│   ├── copier_resultats_ml.py    (copie des résultats ML dans l'application, phase 8)
│   ├── demo_en_ligne/            (chargement de la base de démonstration en ligne, version 2)
│   └── diagramme_er.png
│
├── 03_generateur/                ← phase 2 : jeu de démonstration ; phase 9 : code du générateur (décision D-30)
│   ├── README.md, creer_demo.py  (extraction de la démonstration, phase 2)
│   ├── demo_data/                (jeu de démonstration en Parquet et manifeste, phase 2)
│   └── generateur/               (gen_part1.py … gen_part5_export.py, generer_menuscan.py, meta.py ; publiés en phase 9)
│
├── 04_ingestion/                 ← phase 3 : chargement de la couche brute
│   ├── chargeurs/                (CSV, CSV français, JSON compressé, JSON d'API)
│   ├── journal.sql               (tables raw.chargements et raw.rejets)
│   ├── ingerer.py                (chargement)
│   ├── controler.py              (contrôle des volumes et rapport)
│   ├── rapport_ingestion.md      (rapport généré par controler.py)
│   └── README.md
│
├── 05_dbt/                       ← phase 4 : projet dbt
│   ├── dbt_project.yml, profiles.yml, lancer_dbt.py, README.md (prise en main)
│   ├── models/
│   │   ├── staging/              (stg_*, et preparation/ : prep_*)
│   │   ├── qualite/              (quarantaine, corrections, bilan_qualite)
│   │   ├── intermediate/         (int_* : sessions, commandes, MRR...)
│   │   └── marts/                (9 faits fait_*, 10 dimensions dim_*)
│   ├── seeds/                    (table de correspondance des libellés)
│   ├── snapshots/                (snp_etablissements, SCD2)
│   ├── tests/                    (tests propres au projet)
│   └── macros/                   (nettoyage, règles de rejet)
│
├── 06_orchestration/             ← phase 5 : Airflow
│   ├── Dockerfile                (Airflow 3.3.2 + environnement dbt séparé)
│   ├── README.md                 (pas à pas et dépannage)
│   ├── config/                   (création de la base airflow, adresse de connexion)
│   ├── dags/                     (chaîne quotidienne ; démonstration : menuscan_mois, menuscan_demo_36_mois)
│   ├── demo/                     (livraison d'un mois, remise à zéro, comparaison des bases)
│   └── rapport_demo.md           (résultat de la démonstration mois par mois)
│
├── 07_powerbi/                   ← phases 6 et 7 : rapports au format .pbip (schémas marts et ml)
│   ├── README.md                 (ouverture, lecture des pages, valeurs attendues)
│   ├── outils/                   (generer_pbip.py, modele_def.py, rapports_def.py : génèrent tout le projet)
│   ├── MenuScan.SemanticModel/   (modèle partagé en TMDL : tables, relations, mesures, rôle Gérant dynamique)
│   ├── MenuScan_Startup.pbip
│   └── MenuScan_Etablissement.pbip
│
├── 08_analyse_ml/                ← phase 7 : analyses et ML (même découpage que TuniShop)
│   ├── README.md, 00_ordre_execution.md, CHANGELOG.md
│   ├── 00_commun/                (module menuscan_analytics ; sql/ : schéma ml)
│   ├── 01_eda/                   (01_eda_global)
│   ├── 02_data_mining/           (règles d'association, sensibilité au prix)
│   ├── 03_machine_learning/      (préparation, résiliation, évaluation, publication)
│   ├── 04_livrables/             (rapports EDA, data mining, modélisation ; fiche modèle ; équité ; guide)
│   ├── 05_data/                  (variables hors Git, dictionnaire, lignage)
│   ├── 06_exports/               (figures, tables, modèles, prédictions, journaux)
│   └── tests/                    (tests sans base de données)
│
├── 09_recette/                   ← un dossier par note de validation (README)
│   ├── 01-Application/           (note et PV phase 1, cahier, conception, guide, captures, test au téléphone, audit d'accessibilité)
│   ├── 02-Extensions de l'application/
│   ├── 03-Donnees/
│   ├── 04-Ingestion/
│   ├── 05-Entrepot/              (note, contrôles, capture DBeaver)
│   ├── 06-Orchestration/         (note, contrôles, guide d'automatisation, captures dont l'alerte Telegram)
│   ├── 07-Tableaux de bord/      (note, cahier, dictionnaire, documentation, guide, captures, stabilité de K28)
│   ├── 08-Analyse et ML/
│   ├── 09-Retour dans l'application/  (note, cahier, conception des écrans ML)
│   ├── 10-Cloture/               (note de validation finale et PV de clôture)
│   ├── 11-Mise en ligne/         (note de validation, cahier de recette et preuves de la mise en ligne)
│   └── 12-Nouvelles fonctions/   (note de conception ; un sous-dossier par jalon, nommé par son sujet : note de validation, cahier de recette, preuves et captures)
│
└── docs/                         ← documents transverses et site GitHub Pages (phase 9)
    ├── index.html                (page d'accueil du site de démonstration)
    ├── .nojekyll                 (sert les fichiers tels quels sur GitHub Pages)
    ├── dbt/index.html            (documentation dbt autonome)
    ├── assets/                   (captures recadrées, GIF d'une commande, icône du site)
    ├── 1-Presentation du projet/
    │   ├── MenuScan_Synthese.pdf     (synthèse d'une page, phase 9)
    │   ├── MenuScan_Resume.pdf       (résumé des 10 phases, une page)
    │   ├── MenuScan_Rapport_Projet.docx / .pdf   (rapport de projet, 20 pages, D-48)
    │   ├── MenuScan TN - Explication detaillee du projet global.docx / .pdf   (tout le projet pour un lecteur extérieur, avec captures et glossaire)
    │   ├── MenuScan_PowerBI_Startup.pdf, MenuScan_PowerBI_Etablissement.pdf   (export des rapports, tâche 15)
    │   ├── Presentation du projet.md
    │   └── Questions du jury.md   (préparation de la soutenance, tâche 15)
    ├── 2-Guides techniques/
    │   ├── Installation du poste de travail.md
    │   ├── Arborescence du depot.md
    │   ├── Conventions de nommage et de codage.md
    │   └── Dictionnaire des KPI.md   (généré par outils/dictionnaire_kpi.py, ajout AJ-2)
    └── 3-Exploitation/
        ├── Procedure de contact des etablissements a risque.docx / .pdf   (action A-10)
        └── Protection des donnees.md   (ajout AJ-4)
```

## Ce qui n'est pas dans le dépôt

| Élément | Raison | Où le trouver |
|---|---|---|
| Jeu de données complet (284 Mo) | Taille du dépôt | ZIP dans la page Releases (décision D-15) |
| Dossier `solutions/` du jeu de données | Garder la démarche de nettoyage crédible (décision D-16, comme pour TuniShop) | Conservé en local |
| Fichier `.env` | Contient les mots de passe locaux | Créé à partir de `.env.example` |
| Fichiers `.streamlit/secrets.toml` | Contiennent l'adresse et le mot de passe de la base (poste ou Neon) | Créés à la main sur le poste ; en ligne, saisis dans les réglages de Streamlit Cloud |
| Sortie du générateur (`03_generateur/sortie/`) | Le jeu régénéré contient la vérité terrain, comme `solutions/` | Régénérée par `generateur/generer_menuscan.py` |
| Environnement Python `.venv/` | Recréé par `pip install -r requirements.txt` | – |
| Sorties de dbt (`target/`, `target_demo/`, `logs/`) et d'Airflow | Régénérées à chaque exécution | – |
| Fichiers temporaires de Power BI | Régénérés par Power BI Desktop | – |

## Contenu du fichier .gitignore

```
# Python
.venv/
__pycache__/
*.pyc
.ipynb_checkpoints/

# Secrets
.env
**/.streamlit/secrets.toml

# Données lourdes ou sensibles
menuscan_dataset/
solutions/
*.sqlite

# dbt
05_dbt/target/
05_dbt/target_demo/
05_dbt/logs/
05_dbt/dbt_packages/

# Airflow
06_orchestration/logs/

# MLflow
mlruns/

# Power BI (fichiers locaux)
**/.pbi/localSettings.json
**/.pbi/cache.abf

# Système
.DS_Store
Thumbs.db

# QR codes générés
01_application/qr/sortie/
**/.pbi/
07_powerbi/**/diagramLayout.json
07_powerbi/**/definition/cultures/

# Sortie du générateur (phase 9) : jeu régénéré, dont la vérité terrain
03_generateur/sortie/

# Réglages locaux de VS Code
.vscode/

# Fichiers temporaires d'Office
~$*
```

## Correspondance avec la documentation de la phase 0

Le dossier `00_cadrage/` reprend l'arborescence de la phase 0. Le dossier Environnement et dépôt de la phase 0 n'y est pas recopié : ses fichiers sont placés à la racine (`README.md`) et dans `docs/`.
