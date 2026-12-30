# 09_recette

Un dossier par note de validation. Chaque dossier contient la note (avec son PV quand il existe) et les documents qui l'accompagnent. La note reste le document de référence : les classeurs de recette en sont des extraits fidèles, un onglet par tableau de la note.

| Dossier | Contenu |
|---|---|
| `01-Application` | Note de validation et PV ; cahier de recette ; note de conception de l'application ; guide utilisateur ; captures ; test au téléphone de bout en bout ; audit d'accessibilité WCAG 2.1 AA (script, résultats avant et après) |
| `02-Extensions de l'application` | Note de validation des lots 0 à 3 ; cahier de recette des extensions |
| `03-Donnees` | Note de validation des données ; cahier de recette des données |
| `04-Ingestion` | Note de validation de l'ingestion ; journal de chargement |
| `05-Entrepot` | Note de validation de l'entrepôt ; contrôles de validation ; capture de la connexion DBeaver |
| `06-Orchestration` | Note de validation de l'orchestration ; contrôles ; guide d'automatisation ; recueil des preuves (PDF) ; captures, dont l'alerte Telegram en cas d'échec |
| `07-Tableaux de bord` | Note de validation ; cahier de recette ; dictionnaire des indicateurs ; documentation technique Power BI ; guide utilisateur ; captures ; stabilité de l'indicateur K28 (`k28_stabilite.py` et `.csv`) |
| `08-Analyse et ML` | Note de validation des modèles ; contrôles de la phase ; recueil des preuves (PDF) ; captures. Les rapports d'analyse sont dans `08_analyse_ml/04_livrables` |
| `09-Retour dans l'application` | Note de validation ; cahier de recette ; note de conception des écrans ML ; captures |
| `10-Cloture` | Note de validation finale et PV de clôture (Word et PDF) |
| `11-Mise en ligne` | Note de validation de la mise en ligne (application en ligne) ; cahier de recette ; recueil des preuves (Word et PDF) |
| `12-Nouvelles fonctions` | Note de conception ; un sous-dossier par jalon, nommé par son sujet, avec note de validation, cahier de recette, preuves (Word et PDF) et captures ; jalons validés du 13 au 16/12/2026 (D-70, D-78, D-84, D-89, D-92) |

Les numéros de dossier sont ceux des notes, pas ceux des phases : la note 02 valide les extensions de la phase 1, la note 03 la phase 2, et ainsi de suite.

Documents de conception transverses : `00_cadrage/5-Conception technique`. Rapport de projet, synthèse et résumé : `docs/1-Presentation du projet`. Temps passé reconstitué : `00_cadrage/2-Organisation et pilotage/temps_passe.py` et `.csv`.

## Contrôles finaux (30/12/2026)

Revérification complète du projet, puis corrections. Les preuves sont rangées avec leur sujet.

| Sujet | Changement | Preuve |
|---|---|---|
| Forme | D-47 : 11 jalons (J0 à J10), et non 10 | registre et classeur de pilotage |
| Notebooks ML | contrôle P8 en échec sur une installation neuve (`publication.py`) ; ordre stable des plats recommandés à égalité de ventes | 7 notebooks rejoués : AUC 0,794, 749 recommandations, 27 alertes, 850 DT de MRR menacé, identiques |
| Application | écran Ingénierie de menu en erreur avec pandas 3 quand aucun coût n'est saisi | écran revérifié |
| K28 | le nombre d'établissements où la prévision bat la règle naïve change chaque jour : il est cité en fourchette, **68 à 83 %** (médiane 79 %) | `07-Tableaux de bord/k28_stabilite.py` et `.csv` (59 calculs, du 01/11 au 29/12/2026) |
| Alerte | notification Telegram ou e-mail en cas d'échec de la chaîne de nuit (D-93) | `outils/signaler_echec.py`, `06_orchestration/README.md` §7 ; essai réel : échec volontaire de la chaîne, message Telegram reçu à 18 h 31 (`06-Orchestration/captures/alerte_*`) |
| Power BI | 45 mesures de comparaison à l'année précédente ; 6 contrôles de recette en plus (R50 à R55), page Recette à 55 / 55 | `07_powerbi/outils/modele_def.py`, dictionnaire des indicateurs de restitution (230 mesures) |
| Analyse | la panne du 12/09/2025 analysée | `08_analyse_ml/01_eda/02_eda_panne_12_09_2025.ipynb` |
| Vérité du générateur | élasticités et associations comparées à ce que le générateur a simulé | `08_analyse_ml/02_data_mining/03_comparaison_verite_terrain.ipynb` |
| Accessibilité | audit WCAG 2.1 AA de 15 écrans : 29 défauts du projet corrigés, 0 restant | `01-Application/Audit accessibilite.md` |
| Langues | D-94 : français et arabe pour toutes les formules, Pro comprise ; l'anglais de la règle RG-10 est reporté | registre et classeur de pilotage |
| Rejouabilité | les 36 mois rejoués un par un | `06_orchestration/rapport_demo.md` |
| DBeaver | connexion PostgreSQL sur le port 5440, bases `menuscan_app` et `menuscan_dwh` visibles, `select count(*) from marts.fait_commande` = 106 671 | `05-Entrepot/captures/dbeaver.png` |
| Téléphone | parcours complet à la table T3 du Café La Rotonde, de la commande à l'encaissement | `01-Application/Test au telephone.md`, captures `telephone_parcours_*` |

## Reste à faire par la cheffe de projet

1. **Power BI** : publier le rapport Établissement dans le service Power BI et tester le rôle Gérant avec *Tester en tant que rôle* (demande un compte Microsoft professionnel ou étudiant).
2. **Test utilisateur** : faire essayer l'application à 3 à 5 personnes (gérant, serveur, client), avec le protocole ci-dessous, et écrire un compte rendu d'une page.

### Protocole du test utilisateur (30 minutes par personne)

| Rôle | Tâche donnée, sans aide | Ce qu'on note |
|---|---|---|
| Client | Scanner le QR, commander deux plats dont un avec une préférence, demander l'addition | temps, erreurs, hésitations, phrase dite à voix haute |
| Serveur | Accepter la commande, la marquer servie, encaisser | idem |
| Gérant | Changer un prix, retirer un plat, lire le tableau de bord et dire quel plat mettre en avant | idem, plus : « qu'est-ce qui vous manque ? » |

À la fin, une note de 1 à 5 par écran et les trois problèmes les plus gênants. Le compte rendu cite les personnes par leur rôle, pas par leur nom.
