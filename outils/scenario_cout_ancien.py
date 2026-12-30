# -*- coding: utf-8 -*-
"""Scénario de recette de l'amélioration B3 (nouvelles fonctions) : antidate la saisie d'un coût de revient pour voir l'alerte
« Coûts à vérifier » de l'ingénierie de menu (coût saisi il y a plus de 6 mois). L'application date toujours une saisie
du jour : sans ce script, l'alerte ne peut apparaître qu'au bout de 6 mois.

BASE LOCALE SEULEMENT : le script refuse de tourner sur la démonstration en ligne (connexion chiffrée ou DEMO_EN_LIGNE).
Il ne change que la date de saisie (articles.date_maj_cout), jamais le coût. --annuler remet la date du jour.

Usage, depuis la racine du dépôt, environnement Python activé :
    python outils/scenario_cout_ancien.py "Crêpe Nutella"                 (Café La Rotonde, ETB0019, date du 10/03/2026)
    python outils/scenario_cout_ancien.py "Crêpe Nutella" ETB0019 2026-03-10
    python outils/scenario_cout_ancien.py --annuler "Crêpe Nutella"
"""
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "01_application"))
from sqlalchemy import text  # noqa: E402

logging.getLogger("streamlit").setLevel(logging.ERROR)
from commun import db  # noqa: E402


def main():
    args = sys.argv[1:]
    annuler = "--annuler" in args
    args = [a for a in args if a != "--annuler"]
    if not args:
        sys.exit(__doc__)
    env = db._lire_env()
    if env.get("POSTGRES_SSLMODE", "disable") not in ("disable", "") or env.get("DEMO_EN_LIGNE"):
        sys.exit("Base distante ou démonstration en ligne : scénario refusé (base locale seulement).")
    article, etab = args[0], (args[1] if len(args) > 1 else "ETB0019")
    date = db.maintenant().date() if annuler else (args[2] if len(args) > 2 else "2026-03-10")
    with db.moteur().begin() as c:
        n = c.execute(text("""UPDATE articles SET date_maj_cout = :d
                              WHERE etablissement_id = :e AND nom_article = :a AND cout_revient IS NOT NULL"""),
                      dict(d=date, e=etab, a=article)).rowcount
    if not n:
        sys.exit(f"Aucun coût saisi pour « {article} » ({etab}) : saisir d'abord un coût dans la page Menu.")
    print(f"{article} ({etab}) : coût saisi daté du {date}" + (" (date du jour remise)" if annuler else
          " ; rouvrir l'ingénierie de menu pour voir « Coûts à vérifier »"))


if __name__ == "__main__":
    main()
