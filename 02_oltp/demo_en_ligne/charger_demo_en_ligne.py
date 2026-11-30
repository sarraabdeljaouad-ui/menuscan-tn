# -*- coding: utf-8 -*-
"""Charge (ou remet à zéro) la base de la démonstration en ligne à partir du jeu de démonstration.

Étapes :
  1. convertit les 20 fichiers Parquet de 03_generateur/demo_data en CSV, au format de la couche de référence ;
  2. lance 02_oltp/charger_base_app.py --reinitialiser : schéma, chargement, 11 migrations, contrôles qualité ;
  3. charge les résultats ML des 20 établissements (02_oltp/demo_en_ligne/ml/) et note la copie dans ml_copie.

La base visée est donnée par les variables POSTGRES_HOST, POSTGRES_PORT, POSTGRES_USER, POSTGRES_PASSWORD,
POSTGRES_DB et POSTGRES_SSLMODE (fichier .env ou variables d'environnement, comme pour charger_base_app.py).
Sur GitHub, l'action « Remise à zéro de la démo » lance ce script chaque nuit avec les secrets du dépôt.

Usage, depuis la racine du dépôt, environnement Python activé :
    python 02_oltp/demo_en_ligne/charger_demo_en_ligne.py

Sortie 0 si tout est conforme, 1 sinon.
"""
import csv
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import pyarrow.csv as pacsv
import pyarrow.parquet as pq

ICI = Path(__file__).resolve().parent
OLTP = ICI.parent
RACINE = OLTP.parent
DEMO = RACINE / "03_generateur" / "demo_data"
sys.path.insert(0, str(OLTP))
from charger_base_app import ORDRE, connecter  # noqa: E402

ML = ["ml_score_resiliation", "ml_candidat_commande", "ml_recommandation_plat", "ml_registre_modele"]


def convertir(dossier):
    """Parquet -> CSV (en-tête, valeurs vides pour NULL), dans la disposition de donnees_reference."""
    for t in ORDRE:
        table = pq.read_table(DEMO / f"{t}.parquet")
        sortie = dossier / "evenements" / "evenements_demo.csv" if t == "evenements" else dossier / f"{t}.csv"
        sortie.parent.mkdir(exist_ok=True)
        pacsv.write_csv(table, sortie, pacsv.WriteOptions(quoting_style="needed"))
    print(f"1. {len(ORDRE)} fichiers Parquet convertis en CSV")


def charger_ml():
    publie_le = (ICI / "ml" / "publie_le.txt").read_text(encoding="utf-8").strip()
    copie_le = datetime.now().replace(microsecond=0)
    cnx = connecter()
    try:
        with cnx.cursor() as cur:
            cur.execute("SET search_path TO menuscan")
            for t in ML:
                f = ICI / "ml" / f"{t}.csv"
                with open(f, encoding="utf-8", newline="") as h:
                    attendu = sum(1 for _ in csv.reader(h)) - 1
                    h.seek(0)
                    entete = h.readline().strip()
                    h.seek(0)
                    cur.execute(f"DELETE FROM {t}")
                    cur.copy_expert(f"COPY {t} ({entete}) FROM STDIN WITH (FORMAT csv, HEADER true, NULL '')", h)
                cur.execute(f"SELECT count(*) FROM {t}")
                n = cur.fetchone()[0]
                if n != attendu:
                    raise RuntimeError(f"{t} : {n} lignes chargées pour {attendu} dans le fichier")
                cur.execute("INSERT INTO ml_copie (copie_le, publie_le, nom_table, lignes) VALUES (%s, %s, %s, %s)",
                            (copie_le, publie_le, t, n))
                print(f"   {t:<24} {n:>5} lignes  OK")
        cnx.commit()
    except Exception:
        cnx.rollback()
        raise
    finally:
        cnx.close()


def main():
    with tempfile.TemporaryDirectory() as d:
        dossier = Path(d) / "donnees_reference"
        dossier.mkdir()
        convertir(dossier)
        print("2. Chargement de la base (charger_base_app.py --reinitialiser)")
        r = subprocess.run([sys.executable, str(OLTP / "charger_base_app.py"), "--reinitialiser", "--sans-rapport",
                            "--donnees", str(dossier)])
        if r.returncode != 0:
            sys.exit("Chargement non conforme : résultats ML non chargés.")
    print("3. Résultats ML des établissements de la démo")
    charger_ml()
    print("\nDémonstration prête.")


if __name__ == "__main__":
    main()
