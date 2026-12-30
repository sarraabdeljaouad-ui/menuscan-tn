# -*- coding: utf-8 -*-
"""Contrôle de la démonstration après sa remise à zéro (nouvelles fonctions, ajout AJ-1) : aucune table clé ne doit être vide.

Lancé en dernière étape du workflow « Remise à zéro de la démo » (base Neon) et de l'intégration continue (base locale).
Si une table est vide, le script s'arrête en erreur : le workflow échoue et GitHub prévient le propriétaire du dépôt,
et le badge du README passe au rouge. Les tables de base et les copies affichées par les écrans sont vérifiées.

--simuler-table-vide : ajoute au contrôle une table temporaire vide, créée pour la seule durée de la connexion, pour
voir l'échec sans toucher aux données (essai de l'alerte).

Usage, depuis la racine du dépôt (connexion lue comme charger_base_app.py : .env ou variables d'environnement) :
    python 02_oltp/demo_en_ligne/controler_demo.py
    python 02_oltp/demo_en_ligne/controler_demo.py --simuler-table-vide
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from charger_base_app import connecter  # noqa: E402

TABLES = ["etablissements", "tables_salle", "articles", "sessions", "commandes", "lignes_commande", "utilisateurs",
          "ml_score_resiliation", "ml_registre_modele", "vue360_etablissement", "tb_indicateurs", "ingenierie_menu",
          "ml_suivi_derive", "prevision_affluence"]


def main():
    simuler = "--simuler-table-vide" in sys.argv
    cnx = connecter()
    vides = []
    with cnx.cursor() as cur:
        cur.execute("SET search_path TO menuscan")
        tables = list(TABLES)
        if simuler:
            cur.execute("CREATE TEMP TABLE table_test_vide_aj1 (id integer)")
            tables.append("table_test_vide_aj1")
        for t in tables:
            cur.execute(f"SELECT count(*) FROM {t}")
            n = cur.fetchone()[0]
            print(f"   {t:<24} {n:>7} lignes  {'VIDE' if n == 0 else 'OK'}")
            if n == 0:
                vides.append(t)
    cnx.rollback()
    cnx.close()
    if vides:
        sys.exit(f"Démonstration incomplète : {len(vides)} table(s) vide(s) ({', '.join(vides)}).")
    print(f"Démonstration complète : {len(tables)} tables contrôlées, aucune vide.")


if __name__ == "__main__":
    main()
