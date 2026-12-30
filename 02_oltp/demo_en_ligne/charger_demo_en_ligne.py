# -*- coding: utf-8 -*-
"""Charge (ou remet à zéro) la base de la démonstration en ligne à partir du jeu de démonstration.

Étapes :
  1. convertit les 20 fichiers Parquet de 03_generateur/demo_data en CSV, au format de la couche de référence,
     en décalant toutes les dates d'un nombre entier de semaines pour que la dernière journée d'activité du jeu
     (30/06/2026) tombe dans les 7 derniers jours : les tableaux du gérant ne sont jamais vides ;
  2. lance 02_oltp/charger_base_app.py --reinitialiser : schéma, chargement, migrations, contrôles qualité ;
  3. charge les résultats ML et les indicateurs de la Vue 360 des établissements de la démo (02_oltp/demo_en_ligne/ml/)
     et note la copie dans ml_copie ;
  4. recrée les séquences d'identifiants, supprimées avec le schéma : une application restée allumée pendant
     la remise à zéro ne les recrée pas (elle ne le fait qu'au démarrage) et planterait à la première commande.

La base visée est donnée par les variables POSTGRES_HOST, POSTGRES_PORT, POSTGRES_USER, POSTGRES_PASSWORD,
POSTGRES_DB et POSTGRES_SSLMODE (fichier .env ou variables d'environnement, comme pour charger_base_app.py).
Sur GitHub, l'action « Remise à zéro de la démo » lance ce script chaque nuit avec les secrets du dépôt.

Usage, depuis la racine du dépôt, environnement Python activé :
    python 02_oltp/demo_en_ligne/charger_demo_en_ligne.py

Sortie 0 si tout est conforme, 1 sinon.
"""
import argparse
import csv
import subprocess
import sys
import tempfile
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.csv as pacsv
import pyarrow.parquet as pq

ICI = Path(__file__).resolve().parent
OLTP = ICI.parent
RACINE = OLTP.parent
DEMO = RACINE / "03_generateur" / "demo_data"
sys.path.insert(0, str(OLTP))
from charger_base_app import ORDRE, connecter  # noqa: E402

DERNIER_JOUR = date(2026, 6, 30)   # dernière journée d'activité du jeu de démonstration (sessions, commandes)
NON_DECALEES = {"dim_calendrier"}  # calendrier de référence : jours fériés et Ramadan restent à leur vraie date


def decalage_jours():
    """Nombre de jours (multiple de 7, pour garder les jours de la semaine) qui amène le 30/06/2026 au plus près d'hier."""
    hier = datetime.now(ZoneInfo("Africa/Tunis")).date() - timedelta(days=1)
    return max(0, (hier - DERNIER_JOUR).days // 7 * 7)


def decaler(table, jours):
    """Ajoute `jours` à toutes les colonnes de type date ou horodatage."""
    if not jours:
        return table
    for i, champ in enumerate(table.schema):
        t = champ.type
        if pa.types.is_date32(t):
            col = pc.cast(pc.add(pc.cast(table.column(i), pa.timestamp("s")), pa.scalar(timedelta(days=jours))), pa.date32())
        elif pa.types.is_timestamp(t):
            col = pc.add(table.column(i), pa.scalar(timedelta(days=jours), type=pa.duration(t.unit)))
        else:
            continue
        table = table.set_column(i, champ, col)
    return table


# Résultats ML et, depuis les nouvelles fonctions, indicateurs de la Vue 360 établissement (même photo que les scores, non décalée)
ML = ["ml_score_resiliation", "ml_score_historique", "ml_candidat_commande", "ml_recommandation_plat", "ml_registre_modele",
      "vue360_etablissement", "vue360_usage_mensuel", "vue360_historique", "ingenierie_menu",
      "tb_indicateurs", "tb_affluence", "tb_appels", "tb_alertes", "ml_suivi_derive", "ml_derive_variables",
      "ml_groupe_temoin", "ml_mesure_temoin",
      "ingenierie_historique", "ml_elasticite_categorie", "ml_mesure_ab",
      "tb_saisons", "suggestion_carte", "prevision_affluence", "prevision_evaluation"]


def convertir(dossier, jours):
    """Parquet -> CSV (en-tête, valeurs vides pour NULL), dans la disposition de donnees_reference, dates décalées."""
    for t in ORDRE:
        table = pq.read_table(DEMO / f"{t}.parquet")
        if t not in NON_DECALEES:
            table = decaler(table, jours)
        sortie = dossier / "evenements" / "evenements_demo.csv" if t == "evenements" else dossier / f"{t}.csv"
        sortie.parent.mkdir(exist_ok=True)
        pacsv.write_csv(table, sortie, pacsv.WriteOptions(quoting_style="needed"))
    fin = DERNIER_JOUR + timedelta(days=jours)
    print(f"1. {len(ORDRE)} fichiers Parquet convertis en CSV ; dates décalées de {jours} jours "
          f"(dernière journée d'activité : {fin:%d/%m/%Y})")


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


# Mêmes séquences que SEQUENCES dans 01_application/commun/db.py (nom : table, colonne, préfixe).
SEQUENCES = {
    "seq_session": ("sessions", "session_id", "SES"),
    "seq_evenement": ("evenements", "evenement_id", "EVT"),
    "seq_commande": ("commandes", "commande_id", "CMD"),
    "seq_ligne": ("lignes_commande", "ligne_id", "LIG"),
}


def creer_sequences():
    cnx = connecter()
    try:
        with cnx.cursor() as cur:
            cur.execute("SET search_path TO menuscan")
            for seq, (table, col, pref) in SEQUENCES.items():
                cur.execute(f"CREATE SEQUENCE IF NOT EXISTS {seq}")
                cur.execute(f"""SELECT setval('{seq}', GREATEST(
                    COALESCE((SELECT CAST(SUBSTRING(MAX({col}) FROM {len(pref) + 1}) AS BIGINT) FROM {table}), 0), 1))""")
                print(f"   {seq:<24} {cur.fetchone()[0]:>10}  OK")
        cnx.commit()
    finally:
        cnx.close()


def charger_allergenes():
    """Allergènes types des recettes, pour la démonstration seulement (voir LISEZMOI_allergenes.md). Liste fermée de l'UE."""
    lignes = list(csv.DictReader(open(ICI / "allergenes_demo.csv", encoding="utf-8")))
    cnx = connecter()
    try:
        with cnx.cursor() as cur:
            n = 0
            for l in lignes:
                codes = [c for c in (l["allergenes"] or "").split("|") if c]
                cur.execute("UPDATE menuscan.articles SET allergenes = %s::VARCHAR(20)[] WHERE nom_article = %s", (codes, l["nom_article"]))
                n += cur.rowcount
        cnx.commit()
        print(f"   {n} articles renseignés")
    finally:
        cnx.close()


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--sans-decalage", action="store_true", help="garde les dates d'origine (janvier à juin 2026)")
    a = p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        dossier = Path(d) / "donnees_reference"
        dossier.mkdir()
        convertir(dossier, 0 if a.sans_decalage else decalage_jours())
        print("2. Chargement de la base (charger_base_app.py --reinitialiser)")
        r = subprocess.run([sys.executable, str(OLTP / "charger_base_app.py"), "--reinitialiser", "--sans-rapport",
                            "--donnees", str(dossier)])
        if r.returncode != 0:
            sys.exit("Chargement non conforme : résultats ML non chargés.")
    print("3. Résultats ML des établissements de la démo")
    charger_ml()
    print("4. Séquences d'identifiants")
    creer_sequences()
    print("5. Allergènes de démonstration (allergenes_demo.csv)")
    charger_allergenes()
    print("\nDémonstration prête.")


if __name__ == "__main__":
    main()
