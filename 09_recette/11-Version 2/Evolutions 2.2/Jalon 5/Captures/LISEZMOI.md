# Captures du jalon 5 (évolutions 2.2)

Chaque fichier porte le numéro de sa preuve dans « Preuves du jalon 5 » (MS-DATA-V22-NV5-PRV, v1.0).
Captures recadrées sur la zone utile ; certaines sorties du terminal sont découpées dans une même copie d'écran.

| Preuve | Cas | Fichier | Contenu |
|---|---|---|---|
| P01 | R01 | P01_J5-MIG-01.png | Migrations 001 à 025, 23 contrôles à 0 |
| P02 | R01 | P02_J5-DBT-01.png | dbt build : 410 étapes au vert |
| P03 | R02 | P03_J5-CP-01.png | Copie vers l'application, dont les 4 nouvelles tables |
| P04 | R02 | P04_J5-CP-02.png | Extraction des 4 fichiers de démonstration |
| P05 | R03 | P05_J5-C3-01.png | Tableau de bord, filtre Ramadan : comparaison des deux Ramadans |
| P06 | R04 | P06_J5-C4-01.png | Affluence prévue la semaine prochaine, avec son erreur |
| P07 | R05 | P07_J5-C2-01.png | Menu : suggestion d'une carte du soir |
| P08 | R06 | P08_J5-C2-02.png | Menu : fenêtre « Préparer cette carte » |
| P09 | R07 | P09_J5-AJ1-01.png | Airflow, vue Graph : controle_demarrage en échec, tâches suivantes non lancées |
| P10 | R07 | P10_J5-AJ1-02.png | Airflow, journal de controle_demarrage : « Échec simulé pour essayer l'alerte (AJ-1) » |
| P11 | R08 | P11_J5-AJ1-04.png | Journal echecs_chaine.log : une ligne |
| P12 | R08 | P12_J5-AJ1-03.png | Pilotage ML : carte « Chaîne de nuit : échecs signalés » |
| P13 | R09 | P13_J5-AJ1-05.png | controler_demo.py : code 0, puis code 1 avec une table vide simulée |
| P14 | R10 | P14_J5-CI-02.png | Intégration continue : contrôle de la démonstration chargée |
| P15 | R11 | P15_J5-AJ2-01.png | dictionnaire_kpi.py --verifier sur le poste |
| P16 | R12 | P16_J5-CI-01.png | Intégration continue : contrôle du dictionnaire des KPI |
| P17 | R13 | P17_J5-AJ2-02.png | Dictionnaire des KPI sur GitHub : vue d'ensemble |
| P18 | R13 | P18_J5-AJ2-03.png | Dictionnaire des KPI sur GitHub : fiche K28 |
| P19 | R14 | P19_J5-README-01.png | README : badges au vert |

## Annexes

| Fichier | Contenu |
|---|---|
| Annexes/J5-push.png | Commit et push 48d023e (31 fichiers) |
| Annexes/J5-airflow-apercu.png | Airflow : DAG relu (version v6), controle_demarrage en tête, exécution normale en cours avant l'essai |
| Annexes/J5-I01-openpyxl-absent.png | Incident I-01 : openpyxl absent de l'environnement du poste |
