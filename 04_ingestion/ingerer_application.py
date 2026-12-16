# -*- coding: utf-8 -*-
"""Copie dans l'entrepôt les tables de l'application utiles à l'analyse (évolutions 2.2 de la version 2, tâche 7, D-63).

D-35 gardait les données de l'application hors de l'entrepôt. D-63 la prolonge : les tables utiles à l'analyse entrent
dans raw, comme les fichiers des systèmes sources, et dbt seul calcule les indicateurs (D-57).
  contacts        journal des contacts du succès client (migration 013)   -> raw.application_contacts
  ruptures        articles indisponibles pour une journée (005)          -> raw.application_ruptures
  couts_revient   coûts de revient saisis par les gérants (009)          -> raw.application_couts_revient
  appels          appels des clients et prise en charge (004, 012)       -> raw.application_appels
  avis            notes des clients après le service (008)               -> raw.application_avis
  cartes          cartes saisonnières et leurs articles (017)            -> raw.application_cartes, raw.application_articles_carte
  reglements      règlements partagés d'une addition (020, 021)          -> raw.application_reglements
  transferts      transferts de table (020)                              -> raw.application_transferts

Instantané complet : chaque table cible est vidée puis remplie, dans une seule transaction. Tout est copié en texte
(règle de raw : rien n'est converti ni corrigé). Minimisation : aucun identifiant de compte (auteur, serveur),
aucun commentaire libre des clients, pas de statistiques par serveur (D-60).

Usage, depuis la racine du dépôt, environnement Python activé, base de l'application chargée et migrée :
    python 04_ingestion/ingerer_application.py
À lancer avant dbt (python 05_dbt/lancer_dbt.py build). Après ingerer.py --reinitialiser, relancer ce script.
"""
import csv
import hashlib
import io
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import psycopg2

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
sys.path.insert(0, str(ICI.parent / "02_oltp"))
from ingerer import connexion as connexion_entrepot  # noqa: E402
from charger_base_app import connecter as connexion_application  # noqa: E402

MIGRATIONS = ("004_service_salle", "005_gestion_menu", "008_avis", "009_cout_revient", "012_mode_souhaite",
              "013_journal_contacts", "017_menu_saisonnier", "020_reglements_transferts", "021_partage_suivi")

# table cible dans raw : (table source, requête). L'ordre des colonnes suit journal.sql.
TABLES = {
    "application_contacts": ("contacts_etablissement",
        "SELECT contact_id, etablissement_id, date_heure, canal, joint, suite_donnee, transmis_a, prochaine_action, "
        "mois_alerte, probabilite_alerte FROM menuscan.contacts_etablissement ORDER BY contact_id"),
    "application_ruptures": ("ruptures",
        "SELECT article_id, jour, date_heure FROM menuscan.ruptures ORDER BY article_id, jour"),
    "application_couts_revient": ("articles",
        "SELECT article_id, cout_revient, date_maj_cout FROM menuscan.articles WHERE cout_revient IS NOT NULL "
        "ORDER BY article_id"),
    "application_appels": ("appels",
        "SELECT appel_id, etablissement_id, table_id, session_id, motif, mode_souhaite, date_heure_appel, "
        "date_heure_prise FROM menuscan.appels ORDER BY appel_id"),
    "application_avis": ("avis",
        "SELECT commande_id, etablissement_id, table_id, note, date_heure FROM menuscan.avis ORDER BY commande_id"),
    "application_cartes": ("cartes",
        "SELECT carte_id, etablissement_id, nom, date_debut, date_fin FROM menuscan.cartes ORDER BY carte_id"),
    "application_articles_carte": ("articles_carte",
        "SELECT carte_id, article_id FROM menuscan.articles_carte ORDER BY carte_id, article_id"),
    "application_reglements": ("reglements",
        """SELECT reglement_id, encaissement_id, partage_id, libere_table, etablissement_id, table_id, commande_id, ligne_id, quantite, montant,
                  mode_reglement, partage, part_numero, parts_total, date_heure_reglement FROM menuscan.reglements ORDER BY reglement_id"""),
    "application_transferts": ("transferts_table",
        """SELECT transfert_id, etablissement_id, table_source, table_cible, nb_commandes, date_heure_transfert
           FROM menuscan.transferts_table ORDER BY transfert_id"""),
}


def extraire(cur_app, requete):
    """Résultat de la requête en CSV (texte), avec la liste des colonnes et le nombre de lignes."""
    cur_app.execute(requete)
    colonnes = [d[0] for d in cur_app.description]
    tampon = io.StringIO()
    w = csv.writer(tampon, lineterminator="\n")
    n = 0
    for ligne in cur_app:
        w.writerow(["" if v is None else ("true" if v is True else "false" if v is False else v) for v in ligne])
        n += 1
    return colonnes, tampon.getvalue(), n


def main():
    app = connexion_application()
    with app.cursor() as cur:
        cur.execute("SELECT to_regclass('menuscan.migrations')")
        faites = set()
        if cur.fetchone()[0]:
            cur.execute("SELECT migration_id FROM menuscan.migrations")
            faites = {r[0] for r in cur.fetchall()}
    manquantes = sorted(set(MIGRATIONS) - faites)
    if manquantes:
        sys.exit(f"Migrations manquantes dans menuscan_app : {', '.join(manquantes)}. "
                 "Lancer d'abord python 02_oltp/charger_base_app.py --migrer")

    dwh = connexion_entrepot()
    with dwh.cursor() as cur:
        cur.execute((ICI / "journal.sql").read_text(encoding="utf-8"))
        cur.execute("SELECT nextval('raw.seq_lot')")
        lot = cur.fetchone()[0]
    dwh.commit()

    print(f"Lot {lot} : copie de {len(TABLES)} tables de l'application vers raw")
    t0, total, journal = time.perf_counter(), 0, []
    maintenant = datetime.now(timezone.utc)
    try:
        with app.cursor() as cur_app, dwh.cursor() as cur:
            for cible, (source, requete) in TABLES.items():
                debut = datetime.now(timezone.utc)
                colonnes, donnees, n = extraire(cur_app, requete)
                cur.execute(f'TRUNCATE raw."{cible}"')
                cols = ", ".join(["_lot_id", "_extrait_le"] + colonnes)
                prefixe = f"{lot},{maintenant.isoformat()},"
                avec_tech = "".join(prefixe + l + "\n" for l in donnees.splitlines())
                cur.copy_expert(f'COPY raw."{cible}" ({cols}) FROM STDIN WITH (FORMAT csv)', io.StringIO(avec_tech))
                journal.append((lot, source, cible, n, hashlib.sha256(donnees.encode("utf-8")).hexdigest(), debut,
                                datetime.now(timezone.utc), "copie", None))
                total += n
                print(f"   {source:24s} -> raw.{cible:28s} {n:>7} lignes")
            cur.executemany("""INSERT INTO raw.extractions_application (lot_id, table_source, table_cible, lignes,
                               empreinte_sha256, debut, fin, statut, message) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                            journal)
        dwh.commit()
    except psycopg2.Error as e:
        dwh.rollback()
        with dwh.cursor() as cur:
            cur.execute("""INSERT INTO raw.extractions_application (lot_id, table_source, table_cible, debut, fin, statut,
                           message) VALUES (%s, 'toutes', 'toutes', %s, now(), 'echec', %s)""", (lot, maintenant, str(e)))
        dwh.commit()
        sys.exit(f"Échec, rien n'a été copié : {e}")
    finally:
        app.close()
        dwh.close()
    print(f"Terminé en {time.perf_counter() - t0:.1f} s : {total} lignes copiées (instantané du "
          f"{maintenant.astimezone():%d/%m/%Y %H:%M}).")


if __name__ == "__main__":
    main()
