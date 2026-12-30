"""MenuScan TN - chaîne complète, de la couche brute à l'application (phase 5, complétée en phase 8 : T8.2).

Ordre des tâches (chacune attend la réussite de la précédente) :
    controle_demarrage -> verifier_sources -> ingerer -> controler_volumes -> ingerer_application -> dbt_build -> controler_entrepot
        -> scorer_resiliation -> copier_application

ingerer_application (nouvelles fonctions, D-63) copie dans raw les tables de l'application utiles à l'analyse
(contacts, ruptures, coûts de revient, appels, avis), pour que dbt calcule aussi les indicateurs qui en dépendent.

Les deux dernières tâches (phase 8) appliquent le modèle de résiliation validé au jalon J8 (sans le réentraîner),
publient les scores dans le schéma ml de l'entrepôt, puis les copient dans la base de l'application.

Chaque tâche lance le même script que celui qu'on lance à la main depuis la racine du dépôt :
le DAG n'ajoute aucune logique de traitement, il enchaîne, journalise et s'arrête à la première erreur.
Alerte en cas d'échec (nouvelles fonctions, ajout AJ-1, PO-A1) : à l'échec définitif d'une tâche (après ses reprises),
alerter_echec lance outils/signaler_echec.py, qui écrit dans 06_orchestration/logs/echecs_chaine.log et dans la table
journal_chaine de l'application, affichée dans Pilotage ML, puis envoie une notification Telegram ou e-mail si .env la configure
(contrôles finaux, D-93). Pour l'essayer sans rien casser : déclencher le DAG avec la
configuration {"simuler_echec": true} ; la première tâche, controle_demarrage, échoue alors exprès.
Planification : tous les jours à minuit, heure de Tunis (la chaîne TuniShop tourne à 22 h sous SQL Server Agent). Un DAG est en pause à sa création : l'activer dans l'interface.
Auteure : Sarra Abdeljaouad.
"""
import os
import subprocess
from datetime import timedelta

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

RACINE = os.environ.get("MENUSCAN_RACINE", "/opt/menuscan")      # dépôt monté dans les conteneurs
PYTHON = os.environ.get("MENUSCAN_PYTHON", "python")              # environnement de nos scripts (dbt, pandas)


def commande(script, *arguments):
    """Commande bash qui lance un script du dépôt depuis sa racine ; un code de retour non nul fait échouer la tâche."""
    return f'cd "{RACINE}" && "{PYTHON}" {script} {" ".join(arguments)}'.strip()


def alerter_echec(context):
    """Rappel d'échec (AJ-1) : signale la tâche en échec, sans jamais faire échouer autre chose."""
    ti = context.get("task_instance") or context.get("ti")
    dag_run = context.get("dag_run")
    message = str(context.get("exception") or "échec sans message")
    try:
        subprocess.run([PYTHON, f"{RACINE}/outils/signaler_echec.py", "menuscan_chaine_complete",
                        getattr(ti, "task_id", "inconnue"), getattr(dag_run, "run_id", ""), message],
                       cwd=RACINE, timeout=60, check=False)
    except Exception as err:  # noqa: BLE001
        print(f"Alerte non envoyée : {err}")


with DAG(
    dag_id="menuscan_chaine_complete",
    description="Ingestion, contrôle des volumes, dbt build, contrôle de l'entrepôt, scores K19, copie dans l'application",
    schedule="0 0 * * *",
    start_date=pendulum.datetime(2026, 11, 1, tz="Africa/Tunis"),
    catchup=False,                     # pas de rattrapage des jours passés
    max_active_runs=1,                 # jamais deux chaînes en même temps sur la même base
    default_args={"retries": 1, "retry_delay": timedelta(minutes=2), "on_failure_callback": alerter_echec},
    tags=["menuscan", "phase5", "phase8"],
    doc_md=__doc__,
) as dag:
    controle_demarrage = BashOperator(
        task_id="controle_demarrage",
        bash_command='if [ "{{ (dag_run.conf or {}).get(\'simuler_echec\', False) }}" = "True" ]; then '
                     'echo "Échec simulé pour essayer l\'alerte (AJ-1)"; exit 1; fi; echo "Démarrage normal"',
        retries=0,
        doc_md="Ajout AJ-1 : échoue exprès si le DAG est déclenché avec {\"simuler_echec\": true}, pour essayer l'alerte.",
    )
    verifier_sources = BashOperator(
        task_id="verifier_sources",
        bash_command=f'test -d "{RACINE}/menuscan_dataset/donnees_brutes" '
                     f'&& echo "Dossier donnees_brutes présent" '
                     f'|| (echo "Dossier menuscan_dataset/donnees_brutes introuvable" && exit 1)',
        retries=2,  # au réveil du poste, Airflow peut lancer la tâche avant d'être prêt (« state mismatch », 10/12/2026)
        doc_md="Vérifie que les fichiers bruts sont là avant de lancer la chaîne.",
    )
    ingerer = BashOperator(
        task_id="ingerer",
        bash_command=commande("04_ingestion/ingerer.py"),
        doc_md="Charge dans raw les fichiers nouveaux ou modifiés ; les fichiers inchangés sont ignorés (journal SHA-256).",
    )
    controler_volumes = BashOperator(
        task_id="controler_volumes",
        bash_command=commande("04_ingestion/controler.py"),
        retries=0,                     # un écart de volume ne se corrige pas en relançant
        doc_md="Recompte chaque fichier et le compare au journal et à la base ; échoue au moindre écart.",
    )
    ingerer_application = BashOperator(
        task_id="ingerer_application",
        bash_command=commande("04_ingestion/ingerer_application.py"),
        doc_md="Nouvelles fonctions (D-63) : instantané des tables de l'application utiles à l'analyse dans raw.",
    )
    dbt_build = BashOperator(
        task_id="dbt_build",
        bash_command=commande("05_dbt/lancer_dbt.py", "build"),
        retries=0,                     # un test dbt en échec ne se corrige pas en relançant
        execution_timeout=timedelta(minutes=30),
        doc_md="Construit et teste l'entrepôt (staging, intermediate, marts, snapshot, 27 règles DQ).",
    )
    controler_entrepot = BashOperator(
        task_id="controler_entrepot",
        bash_command=commande("05_dbt/controler_entrepot.py"),
        doc_md="Compare l'entrepôt à la référence et écrit 05_dbt/rapport_validation.md.",
    )

    scorer_resiliation = BashOperator(
        task_id="scorer_resiliation",
        bash_command=commande("08_analyse_ml/03_machine_learning/scorer_resiliation.py"),
        retries=0,                     # un contrôle de publication en écart ne se corrige pas en relançant
        doc_md="Applique le modèle K19 validé (resiliation_modele.json) au dernier mois, recalcule les candidats à la formule "
               "Commande, publie les deux tables dans le schéma ml et lance les 8 contrôles. Ne réentraîne rien.",
    )
    copier_application = BashOperator(
        task_id="copier_application",
        bash_command=commande("02_oltp/copier_resultats_ml.py"),
        doc_md="Copie les résultats du schéma ml dans la base de l'application (migrations 010 et 011), en une transaction.",
    )

    (controle_demarrage >> verifier_sources >> ingerer >> controler_volumes >> ingerer_application >> dbt_build >> controler_entrepot
     >> scorer_resiliation >> copier_application)
