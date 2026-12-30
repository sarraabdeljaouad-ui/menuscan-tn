# -*- coding: utf-8 -*-
"""Copie les résultats de la phase 7 (schéma ml de l'entrepôt) dans la base applicative (T8.1, exigence EF-14),
et, depuis les nouvelles fonctions, les indicateurs de la Vue 360 établissement (schéma application, migration 014, D-57).

L'application ne lit jamais l'entrepôt : elle lit des copies dans menuscan_app (migration 010).
La copie se fait en une seule transaction côté application : en cas d'erreur, les anciennes copies restent en place.

Usage, depuis la racine du dépôt, environnement Python activé, après 08_analyse_ml/03_machine_learning/04_publication_resultats :
    python 02_oltp/copier_resultats_ml.py
Dans la chaîne Airflow (tâche copier_application), après le scoring mensuel.

Contrôles en fin de copie : nombre de lignes identique à la source, aucun établissement inconnu.
"""
import os
import sys
from datetime import datetime

import psycopg2
from psycopg2.extras import execute_values

from charger_base_app import connecter, lire_env

COL_VUE360 = ("etablissement_id, nom_etablissement, ville, formule_actuelle_id, formule_actuelle, prix_mensuel_ht, "
              "formule_inclut_commande, periodicite_facturation, date_signature, date_mise_en_service, nom_canal, nb_tables, "
              "statut_etablissement, date_resiliation, date_debut, date_fin, nb_mois, sessions, tables_jours, "
              "k12_sessions_table_jour, k12_parc, sessions_formule_commande, k13_taux_commande, k13_parc_formule, "
              "factures_emises, factures_payees_retard, factures_impayees, k17_taux_retard, k17_taux_retard_parc, "
              "tickets, tickets_resolus, k18_delai_median_h, k18_satisfaction, k18_satisfaction_parc")

COL_TB = ("etablissement_id, periode, ordre, date_debut, date_fin, ca_servi, commandes_servies, articles_servis, panier_moyen, "
          "taux_commande, delai_service, ca_precedent, commandes_precedentes, panier_precedent, delai_precedent, sessions, "
          "sessions_article, sessions_avec_commande_possible, sessions_panier, sessions_commande, nb_avis, note_moyenne")
COL_INGENIERIE = ("etablissement_id, article_id, nom_article, nom_categorie, statut_article, date_debut, date_fin, nb_jours, "
                  "vues_fiche, commandes, quantite, jours_rupture, jours_hors_saison, jours_disponibles, quantite_ajustee, "
                  "ca_ttc, statut_cout, cout_revient, marge_ttc, marge_unitaire, nb_plats, seuil_popularite, "
                  "seuil_marge_unitaire, classe")
COL_SAISONS = ("etablissement_id, annee, date_debut, date_fin, jours, commandes_servies, ca_servi, panier_moyen, part_soir, "
               "commandes_par_jour, plats_en_tete, annee_precedente, ca_precedent, commandes_precedentes, panier_precedent, "
               "part_soir_precedente, commandes_par_jour_precedentes, plats_en_tete_precedents")
TABLES = {
    # table de l'application : (requête sur l'entrepôt, colonnes)
    "ml_score_resiliation": (
        """SELECT s.etablissement_id, s.mois_observe, s.probabilite, s.rang, s.alerte, s.facteur_1, s.facteur_2,
                  s.facteur_3, a.mrr_ht, s.version_modele, s.publie_le
           FROM ml.score_resiliation s
           LEFT JOIN marts.fait_abonnement_mensuel a ON a.etablissement_id = s.etablissement_id AND a.mois = s.mois_observe""",
        "etablissement_id, mois_observe, probabilite, rang, alerte, facteur_1, facteur_2, facteur_3, mrr_ht, "
        "version_modele, publie_le"),
    "ml_candidat_commande": (
        """SELECT etablissement_id, sessions_table_jour_3m, seuil_usage, probabilite_resiliation, publie_le
           FROM ml.candidat_commande""",
        "etablissement_id, sessions_table_jour_3m, seuil_usage, probabilite_resiliation, publie_le"),
    "ml_recommandation_plat": (
        "SELECT etablissement_id, plat, rang, plat_recommande, motif, publie_le FROM ml.recommandation_plat",
        "etablissement_id, plat, rang, plat_recommande, motif, publie_le"),
    "ml_registre_modele": (  # migration 011 (page Pilotage ML)
        "SELECT modele, version, algorithme, mesure, valeur, bas_95, haut_95, decision, publie_le FROM ml.registre_modele",
        "modele, version, algorithme, mesure, valeur, bas_95, haut_95, decision, publie_le"),
    # Historique des scores sur 3 mois (nouvelles fonctions, migration 015, amélioration A2)
    "ml_score_historique": (
        "SELECT etablissement_id, mois_observe, probabilite, rang, alerte, publie_le FROM ml.score_historique",
        "etablissement_id, mois_observe, probabilite, rang, alerte, publie_le"),
    # Suivi de la dérive du modèle (nouvelles fonctions, migration 022, tâche 13) : AUC glissante et PSI des variables
    "ml_suivi_derive": (
        """SELECT mois_observe, etablissements, resiliations, auc_mois, resiliations_fenetre, auc_glissante, bas_95, haut_95,
                  statut, seuil, version_modele, publie_le FROM ml.suivi_derive""",
        "mois_observe, etablissements, resiliations, auc_mois, resiliations_fenetre, auc_glissante, bas_95, haut_95, "
        "statut, seuil, version_modele, publie_le"),
    "ml_derive_variables": (
        "SELECT mois_observe, variable, psi, niveau, publie_le FROM ml.derive_variables",
        "mois_observe, variable, psi, niveau, publie_le"),
    # Groupe témoin des alertes (nouvelles fonctions, migration 023, amélioration A4, PO-13)
    "ml_groupe_temoin": (
        "SELECT etablissement_id, mois_observe, probabilite, groupe, publie_le FROM ml.groupe_temoin",
        "etablissement_id, mois_observe, probabilite, groupe, publie_le"),
    "ml_mesure_temoin": (
        """SELECT periode, mois_observe, alertes_contact, resiliations_contact, alertes_temoin, resiliations_temoin,
                  taux_contact, taux_temoin, ecart_points, bas_95, haut_95, campagne, publie_le FROM ml.mesure_temoin""",
        "periode, mois_observe, alertes_contact, resiliations_contact, alertes_temoin, resiliations_temoin, "
        "taux_contact, taux_temoin, ecart_points, bas_95, haut_95, campagne, publie_le"),
    # Améliorations B2, B4 et B5 (nouvelles fonctions, migration 024)
    "ingenierie_historique": (
        """SELECT etablissement_id, article_id, nom_article, nom_categorie, mois, quantite, quantite_ajustee, marge_unitaire,
                  statut_cout, classe FROM application.app_ingenierie_menu_historique""",
        "etablissement_id, article_id, nom_article, nom_categorie, mois, quantite, quantite_ajustee, marge_unitaire, "
        "statut_cout, classe"),
    "ml_elasticite_categorie": (
        """SELECT categorie, elasticite, bas_95, haut_95, plats_informatifs, lecture, effet_hausse_5pc_sur_ca, publie_le
           FROM ml.elasticite_categorie""",
        "categorie, elasticite, bas_95, haut_95, plats_informatifs, lecture, effet_hausse_5pc_sur_ca, publie_le"),
    "ml_mesure_ab": (
        "SELECT groupe, tables, commandes, prises, taux, ecart_points, bas_95, haut_95, campagne, publie_le FROM ml.mesure_ab",
        "groupe, tables, commandes, prises, taux, ecart_points, bas_95, haut_95, campagne, publie_le"),
    # Améliorations C2 à C4 (nouvelles fonctions, migration 025) : modèles dbt du schéma application (D-57)
    "tb_saisons": (f"SELECT {COL_SAISONS} FROM application.app_tableau_bord_saisons", COL_SAISONS),
    "suggestion_carte": (
        """SELECT etablissement_id, annee_ramadan, rang, article_id, nom_article, nom_categorie, quantite_soir, commandes_ramadan,
                  part_soir_ramadan, part_soir_hors FROM application.app_suggestion_carte""",
        "etablissement_id, annee_ramadan, rang, article_id, nom_article, nom_categorie, quantite_soir, commandes_ramadan, "
        "part_soir_ramadan, part_soir_hors"),
    "prevision_affluence": ("SELECT etablissement_id, jour_semaine, heure, commandes_prevues FROM application.app_prevision_affluence",
                            "etablissement_id, jour_semaine, heure, commandes_prevues"),
    "prevision_evaluation": (
        """SELECT etablissement_id, date_debut, date_fin, jours, commandes_par_jour, erreur_moyenne, erreur_naive
           FROM application.app_prevision_evaluation""",
        "etablissement_id, date_debut, date_fin, jours, commandes_par_jour, erreur_moyenne, erreur_naive"),
    # Ingénierie de menu (nouvelles fonctions, migration 016, D-62, D-67) : classe K22 calculée par dbt
    "ingenierie_menu": (f"SELECT {COL_INGENIERIE} FROM application.app_ingenierie_menu", COL_INGENIERIE),
    # Tableau de bord du gérant (nouvelles fonctions, migration 018, D-66, PO-12)
    "tb_indicateurs": (f"SELECT {COL_TB} FROM application.app_tableau_bord", COL_TB),
    "tb_affluence": ("SELECT etablissement_id, jour_semaine, heure, commandes_servies FROM application.app_tableau_bord_affluence",
                     "etablissement_id, jour_semaine, heure, commandes_servies"),
    "tb_appels": ("SELECT etablissement_id, appels, appels_pris, delai_moyen_min, part_moins_3_min FROM application.app_tableau_bord_appels",
                  "etablissement_id, appels, appels_pris, delai_moyen_min, part_moins_3_min"),
    "tb_alertes": ("SELECT etablissement_id, rang, type_alerte, texte, lien, ecart FROM application.app_tableau_bord_alertes",
                   "etablissement_id, rang, type_alerte, texte, lien, ecart"),
    # Vue 360 établissement (nouvelles fonctions, migration 014, décision D-57) : indicateurs calculés par dbt (schéma application)
    "vue360_etablissement": (f"SELECT {COL_VUE360} FROM application.app_vue360_etablissement", COL_VUE360),
    "vue360_usage_mensuel": (
        "SELECT etablissement_id, mois, sessions, sessions_avec_commande FROM application.app_vue360_usage_mensuel",
        "etablissement_id, mois, sessions, sessions_avec_commande"),
    "vue360_historique": (
        "SELECT etablissement_id, date_evenement, type_evenement, libelle, alerte FROM application.app_vue360_historique",
        "etablissement_id, date_evenement, type_evenement, libelle, alerte"),
}
MIGRATIONS = ("010_resultats_ml", "011_registre_ml", "014_vue360", "015_historique_scores", "016_ingenierie_menu", "018_tableau_bord",
              "022_suivi_derive", "023_groupe_temoin", "024_menu_apres_mesure",
              "025_saisons_prevision_alertes")


def connecter_entrepot():
    env = lire_env()
    return psycopg2.connect(host=env.get("POSTGRES_HOST", "127.0.0.1"), port=env.get("POSTGRES_PORT", "5440"),
                            user=env.get("POSTGRES_USER"), password=env.get("POSTGRES_PASSWORD"),
                            dbname=os.environ.get("MENUSCAN_DWH", "menuscan_dwh"), connect_timeout=10)


def main():
    dwh, app = connecter_entrepot(), connecter()
    try:
        with dwh.cursor() as cur:
            cur.execute("SELECT max(publie_le) FROM ml.journal_publication")
            publie_le = cur.fetchone()[0]
            if publie_le is None:
                sys.exit("Schéma ml vide : lancer d'abord 08_analyse_ml/03_machine_learning/04_publication_resultats.")
            donnees = {}
            for table, (sql, _) in TABLES.items():
                cur.execute(sql)
                donnees[table] = cur.fetchall()
        with app.cursor() as cur:
            cur.execute("SET search_path TO menuscan")
            cur.execute("SELECT count(*) FROM migrations WHERE migration_id = ANY(%s)", (list(MIGRATIONS),))
            if cur.fetchone()[0] < len(MIGRATIONS):
                sys.exit(f"Migration manquante ({', '.join(MIGRATIONS)}) : lancer python 02_oltp/charger_base_app.py --migrer")
            copie_le = datetime.now().replace(microsecond=0)
            for table, (_, colonnes) in TABLES.items():
                cur.execute(f"DELETE FROM {table}")
                execute_values(cur, f"INSERT INTO {table} ({colonnes}) VALUES %s", donnees[table])
                cur.execute(f"SELECT count(*) FROM {table}")
                n = cur.fetchone()[0]
                if n != len(donnees[table]):
                    raise RuntimeError(f"{table} : {n} lignes copiées pour {len(donnees[table])} lues")
                cur.execute("INSERT INTO ml_copie (copie_le, publie_le, nom_table, lignes) VALUES (%s, %s, %s, %s)",
                            (copie_le, publie_le, table, n))
                print(f"   {table} : {n} lignes")
        app.commit()
        print(f"Copie terminée : résultats publiés le {publie_le:%d/%m/%Y %H:%M}, copiés le {copie_le:%d/%m/%Y %H:%M}")
    except Exception:
        app.rollback()
        raise
    finally:
        dwh.close()
        app.close()


if __name__ == "__main__":
    main()
