# -*- coding: utf-8 -*-
"""Extrait les résultats de la phase 7 et les indicateurs de la Vue 360 (nouvelles fonctions) pour les établissements du jeu
de démonstration (démonstration en ligne).

La base de la démonstration en ligne n'a pas d'entrepôt : les résultats ML y sont chargés depuis les fichiers CSV
de 02_oltp/demo_en_ligne/ml/, produits par ce script à partir du schéma ml de l'entrepôt local.
Scores, candidats, recommandations et Vue 360 : seulement les établissements de la démo ; registre des modèles : en entier.

Usage, depuis la racine du dépôt, environnement Python activé, entrepôt chargé et schéma ml publié :
    python 02_oltp/demo_en_ligne/extraire_ml_demo.py
    python 02_oltp/demo_en_ligne/extraire_ml_demo.py ml_mesure_ab ingenierie_historique   # seulement ces fichiers
Avec des noms de tables, seuls leurs fichiers sont réécrits : les autres fichiers et publie_le.txt ne changent pas.
"""
import csv
import json
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent))
from copier_resultats_ml import TABLES, connecter_entrepot  # noqa: E402

RACINE = ICI.parent.parent
DEMO = json.loads((RACINE / "03_generateur" / "demo_data" / "manifeste.json").read_text(encoding="utf-8"))["etablissements"]


def main():
    choix = sys.argv[1:]
    inconnues = set(choix) - set(TABLES)
    if inconnues:
        sys.exit(f"Tables inconnues : {', '.join(sorted(inconnues))}")
    cnx = connecter_entrepot()
    with cnx.cursor() as cur:
        cur.execute("SELECT max(publie_le) FROM ml.journal_publication")
        publie_le = cur.fetchone()[0]
        for table, (sql, colonnes) in TABLES.items():
            if choix and table not in choix:
                continue
            cur.execute(sql)
            noms = [c.strip() for c in colonnes.split(",")]
            lignes = cur.fetchall()
            if "etablissement_id" in noms:
                i = noms.index("etablissement_id")
                lignes = [r for r in lignes if r[i] in DEMO]
            with open(ICI / "ml" / f"{table}.csv", "w", encoding="utf-8", newline="") as f:
                w = csv.writer(f)
                w.writerow(noms)
                w.writerows(["" if v is None else v for v in r] for r in lignes)
            print(f"   {table} : {len(lignes)} lignes")
    if not choix:
        (ICI / "ml" / "publie_le.txt").write_text(f"{publie_le:%Y-%m-%d %H:%M:%S}\n", encoding="utf-8")
    cnx.close()


if __name__ == "__main__":
    main()
