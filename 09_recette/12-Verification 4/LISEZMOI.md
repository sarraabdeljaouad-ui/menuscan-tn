# Vérification 4 (30/12/2026)

Revérification complète du projet après la clôture de la version 2.2, puis corrections. Ce dossier garde les preuves ; les corrections elles-mêmes sont dans les dossiers concernés.

## Ce qui a été corrigé ou ajouté

| Sujet | Changement | Preuve |
|---|---|---|
| Forme | D-47 : 11 jalons (J0 à J10), et non 10 ; registre en version 1.43 | registre et classeur de pilotage |
| Notebooks ML | contrôle P8 en échec sur une installation neuve (`publication.py`) ; ordre stable des plats recommandés à égalité de ventes | 7 notebooks rejoués : AUC 0,794, 749 recommandations, 27 alertes, 850 DT de MRR menacé, identiques |
| Application | écran Ingénierie de menu en erreur avec pandas 3 quand aucun coût n'est saisi | écran revérifié |
| K28 | le nombre d'établissements où la prévision bat la règle naïve change chaque jour : il est maintenant cité en fourchette, **68 à 83 %** (médiane 79 %) | `k28_stabilite.py`, `k28_stabilite.csv` (59 calculs, du 01/11 au 29/12/2026) |
| Alerte | notification Telegram ou e-mail en cas d'échec de la chaîne de nuit (D-93, registre 1.44) | `outils/signaler_echec.py`, `06_orchestration/README.md` §7 ; essai réel le 30/12/2026 : échec volontaire de la chaîne, message Telegram reçu à 18 h 31 (`captures/`) |
| Power BI | 45 mesures de comparaison à l'année précédente (dossier « 11. Comparaison A-1 ») ; 6 contrôles de recette en plus (R50 à R55) | `07_powerbi/outils/modele_def.py`, dictionnaire des indicateurs de restitution (230 mesures) |
| Analyse | la panne du 12/09/2025 analysée | `08_analyse_ml/01_eda/02_eda_panne_12_09_2025.ipynb` |
| Vérité du générateur | élasticités et associations comparées à ce que le générateur a simulé (demande du jury blanc) | `08_analyse_ml/02_data_mining/03_comparaison_verite_terrain.ipynb` |
| Accessibilité | audit WCAG 2.1 AA de 15 écrans : 29 défauts du projet corrigés, 0 restant | `Audit accessibilite.md` |
| Langues | D-94 : français et arabe pour toutes les formules, Pro comprise ; l'anglais de la règle RG-10 est reporté (registre 1.45) | registre et classeur de pilotage |
| Rejouabilité | les 36 mois rejoués un par un en version 2.2 | `06_orchestration/rapport_demo.md` |

## Ce qui reste à faire par la cheffe de projet

Ces étapes demandent ses comptes, son téléphone ou de vraies personnes. Chacune fait gagner un point de la grille ou ferme une case du plan d'exécution.

1. **Power BI** : page Recette à **55 / 55** dans Power BI Desktop, confirmée le 30/12/2026. Reste à publier le rapport Établissement dans le service Power BI (essai gratuit de la licence Pro) et tester le rôle Gérant avec *Tester en tant que rôle* : capture.
2. **Alerte** : fait le 30/12/2026. Bot Telegram « MenuScan alertes » configuré ; échec volontaire de la chaîne (`simuler_echec`) à 18 h 31, notification reçue dans la minute (`captures/alerte_telegram.jpg`, `captures/alerte_airflow.png`).
3. **DBeaver** : fait le 30/12/2026. Connexion PostgreSQL sur le port 5440, bases `menuscan_app` et `menuscan_dwh` visibles, `select count(*) from marts.fait_commande` = 106 671 (`captures/dbeaver.png`).
4. **Téléphone** : fait le 30/12/2026, table T3 du Café La Rotonde, de la commande à l'encaissement (`Test au telephone.md`, captures `telephone_parcours_*`).
5. **Test utilisateur** : faire essayer l'application à 3 à 5 personnes (gérant, serveur, client), avec le protocole ci-dessous, et écrire un compte rendu d'une page.
6. **Profil GitHub et portfolio** : épingler le dépôt sur le profil et l'ajouter au portfolio, à côté de TuniShop.

### Protocole du test utilisateur (30 minutes par personne)

| Rôle | Tâche donnée, sans aide | Ce qu'on note |
|---|---|---|
| Client | Scanner le QR, commander deux plats dont un avec une préférence, demander l'addition | temps, erreurs, hésitations, phrase dite à voix haute |
| Serveur | Accepter la commande, la marquer servie, encaisser | idem |
| Gérant | Changer un prix, retirer un plat, lire le tableau de bord et dire quel plat mettre en avant | idem, plus : « qu'est-ce qui vous manque ? » |

À la fin, une note de 1 à 5 par écran et les trois problèmes les plus gênants. Le compte rendu cite les personnes par leur rôle, pas par leur nom.

## Temps passé (reconstitué le 30/12/2026)

Aucun temps n'a été noté pendant le projet. `temps_passe.py` le reconstitue à partir des heures des commits, des fichiers Office, des notebooks et des PDF : les traces à moins de 60 minutes d'écart forment une séance, et chaque séance compte 30 minutes de préparation. Résultat dans `temps_passe.csv` : 16 jours avec des traces, 45 à 56 heures visibles, soit environ 6 à 7 jours de 8 heures, contre 80 jours prévus au business case. C'est un plancher : la version 1 n'a aucun commit avant le 29/11, et le travail fait sans rien enregistrer n'est pas compté. Relancer à la racine du dépôt : `python "09_recette/12-Verification 4/temps_passe.py"`.
