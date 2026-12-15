# -*- coding: utf-8 -*-
"""Alerte en cas d'échec de la chaîne de nuit (évolutions 2.2, ajout AJ-1, PO-A1 tranché : journal et Pilotage ML).

Appelé par Airflow à l'échec définitif d'une tâche du DAG menuscan_chaine_complete (fonction alerter_echec du DAG),
ou à la main pour un essai. Écrit une ligne dans 06_orchestration/logs/echecs_chaine.log (dossier non publié, monté dans
les conteneurs) et une ligne dans la table journal_chaine de l'application (migration 025), lue par la page Pilotage ML.
Si la base ne répond pas, la ligne du fichier suffit : le script ne lève jamais d'erreur (une alerte ne doit pas échouer).

Usage, depuis la racine du dépôt :
    python outils/signaler_echec.py <dag> <tâche> <exécution> "<message>"
Dépendance : psycopg2 (présent dans l'environnement Python d'Airflow).
"""
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "02_oltp"))


def main():
    dag, tache, execution, message = (sys.argv[1:5] + ["", "", "", ""])[:4]
    message = " ".join(message.split())[:500] or "échec sans message"
    quand = datetime.now(ZoneInfo("Africa/Tunis")).replace(tzinfo=None, microsecond=0)
    journal = RACINE / "06_orchestration" / "logs" / "echecs_chaine.log"
    journal.parent.mkdir(parents=True, exist_ok=True)
    with open(journal, "a", encoding="utf-8") as f:
        f.write(f"{quand:%Y-%m-%d %H:%M:%S}\t{dag}\t{tache}\t{execution}\t{message}\n")
    try:
        from charger_base_app import connecter
        cnx = connecter()
        with cnx.cursor() as cur:
            cur.execute("SET search_path TO menuscan")
            cur.execute("INSERT INTO journal_chaine (date_heure, dag, tache, execution, message) VALUES (%s, %s, %s, %s, %s)",
                        (quand, dag, tache, execution, message))
        cnx.commit()
        cnx.close()
        print(f"Échec signalé : {tache} ({execution}) à {quand:%d/%m/%Y %H:%M}, journal et application")
    except Exception as err:  # noqa: BLE001 - l'alerte ne doit jamais faire échouer autre chose
        print(f"Échec signalé dans le journal seulement (base injoignable : {err})")


if __name__ == "__main__":
    main()
