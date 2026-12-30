"""Stabilité de l'indicateur K28 selon la date du calcul (contrôles finaux, 30/12/2026).

K28 est recalculé chaque nuit sur les 28 jours qui précèdent la veille : le nombre d'établissements pour lesquels la
prévision bat la règle naïve « comme la semaine dernière » change donc d'un jour à l'autre. Ce script rejoue le modèle
app_prevision_evaluation pour chaque date de fin d'analyse entre deux bornes et écrit k28_stabilite.csv.

Préalable : depuis 05_dbt, `python lancer_dbt.py compile -s app_prevision_evaluation` (ou `dbt compile`).
Usage : python k28_stabilite.py [debut AAAA-MM-JJ] [fin AAAA-MM-JJ]
"""
import csv, datetime as dt, os, re, statistics, sys
from pathlib import Path
from sqlalchemy import create_engine, text

RACINE = Path(__file__).resolve().parents[2]
SQL = RACINE / "05_dbt/target/compiled/menuscan/models/application/app_prevision_evaluation.sql"


def main():
    debut = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else dt.date(2026, 11, 1)
    fin = dt.date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else dt.date(2026, 12, 29)
    sql = SQL.read_text(encoding="utf-8")
    motif = r"least\(current_date - 1, '[^']+'::date\)"
    if len(re.findall(motif, sql)) != 1:
        sys.exit("Fenêtre d'analyse introuvable dans le SQL compilé : recompiler le modèle.")
    e = create_engine("postgresql+psycopg2://{u}:{p}@{h}:{po}/{db}".format(
        u=os.getenv("POSTGRES_USER", "menuscan"), p=os.getenv("POSTGRES_PASSWORD", ""),
        h=os.getenv("POSTGRES_HOST", "127.0.0.1"), po=os.getenv("POSTGRES_PORT", "5440"),
        db=os.getenv("MENUSCAN_DWH", "menuscan_dwh")))
    lignes, d = [], debut
    with e.connect() as c:
        while d <= fin:
            q = re.sub(motif, f"'{d}'::date", sql)
            mieux, total = c.execute(text(
                f"select count(*) filter (where erreur_moyenne < erreur_naive), count(*) from ({q}) t")).fetchone()
            lignes.append({"date_fin_analyse": d.isoformat(), "mieux_que_naive": mieux, "etablissements": total,
                           "part_pct": round(100 * mieux / total, 1)})
            d += dt.timedelta(days=1)
    with open(Path(__file__).with_name("k28_stabilite.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(lignes[0]), lineterminator="\n")
        w.writeheader(); w.writerows(lignes)
    parts = [l["part_pct"] for l in lignes]
    print(f"{len(lignes)} calculs du {debut:%d/%m/%Y} au {fin:%d/%m/%Y} : "
          f"de {min(parts)} % à {max(parts)} %, médiane {statistics.median(parts)} %")


if __name__ == "__main__":
    main()
