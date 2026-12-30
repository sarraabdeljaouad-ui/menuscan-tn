# -*- coding: utf-8 -*-
"""Scénario de recette du service (nouvelles fonctions, tâche 11, maquette Serveur 1) : met une salle dans un état réaliste
pour voir le plan de salle et la file « À faire maintenant » d'un coup.

BASE LOCALE SEULEMENT : le script refuse de tourner sur la démonstration en ligne (connexion chiffrée ou DEMO_EN_LIGNE).
Il passe par les fonctions de l'application (sessions, appels, commandes), puis recule les heures pour simuler l'attente.
Il prend les premières tables libres de l'établissement, dans l'ordre des numéros :
    1 appel serveur (2 min), 1 addition en espèces sur une table servie (4 min), 1 commande prête (1 min),
    1 nouvelle commande, 2 commandes en préparation (3 et 7 min), 1 table servie depuis 9 min, 1 depuis 24 min,
    1 menu ouvert, 1 addition à partager (2 commandes servies, 7 articles ; tâche 12).
--liberer : remet la salle à zéro avant un nouveau scénario (appels pris, commandes en cours annulées,
    additions encaissées en espèces).
Les commandes créées sont de vraies commandes de test : elles restent dans la base locale (encaissez-les ou laissez-les).

Usage, depuis la racine du dépôt, environnement Python activé :
    python outils/scenario_service.py            (Café La Rotonde, ETB0019)
    python outils/scenario_service.py ETB0005
    python outils/scenario_service.py --liberer      (ou : --liberer ETB0005)
"""
import logging
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "01_application"))
from sqlalchemy import text  # noqa: E402

logging.getLogger("streamlit").setLevel(logging.ERROR)  # pas d'avertissements de Streamlit hors de l'application
from commun import db  # noqa: E402


def reculer(table, cle, valeur, minutes, *colonnes):
    h = db.maintenant() - timedelta(minutes=minutes)
    with db.moteur().begin() as c:
        c.execute(text(f"UPDATE {table} SET " + ", ".join(f"{col} = :h" for col in colonnes) + f" WHERE {cle} = :v"), dict(h=h, v=valeur))


def liberer(etab):
    """Appels pris, commandes en cours annulées, additions encaissées : toutes les tables redeviennent libres
    (sauf « menu ouvert », qui s'efface seul après 30 minutes)."""
    n = 0
    for a in db.appels_en_attente(etab):
        db.prendre_appel(etab, a["appel_id"], None)
    for c in db.commandes_actives(etab):
        db.annuler(etab, c["commande_id"])
    for t in db.etat_tables(etab):
        if t["a_encaisser"]:
            db.encaisser(etab, t["table_id"], "especes")
            n += 1
    print(f"Salle remise à zéro pour {etab} : {n} addition(s) encaissée(s).")


def main():
    env = db._lire_env()
    if env.get("POSTGRES_SSLMODE", "disable") not in ("disable", "") or env.get("DEMO_EN_LIGNE"):
        sys.exit("Refusé : ce script ne tourne que sur la base locale.")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    etab = args[0] if args else "ETB0019"
    if "--liberer" in sys.argv:
        liberer(etab)
        return
    libres = [t for t in db.etat_tables(etab) if not (t["appel"] or t["commande"] or t["a_encaisser"] or t["ouvert"])]
    if len(libres) < 10:
        sys.exit(f"Il faut 10 tables libres, il y en a {len(libres)}. Lancez d'abord : python outils/scenario_service.py --liberer")
    arts = [a for a in db.menu(etab)][:8]
    if len(arts) < 3:
        sys.exit("Pas assez d'articles au menu.")

    def commande(t, n_articles):
        sid = db.ouvrir_session(t["table_id"], etab, "android")
        panier = {}
        for i in range(n_articles):
            a = arts[i % len(arts)]["article_id"]
            panier[a] = panier.get(a, 0) + 1
        return sid, db.passer_commande(sid, t["table_id"], etab, panier)

    def jusqu_a(cid, statut):
        ordre = ["nouvelle", "en_prepa", "prete", "servie"]
        for _ in range(ordre.index(statut)):
            db.avancer(etab, cid)

    t = iter(libres)
    # 1. Appel serveur
    a = next(t); sid = db.ouvrir_session(a["table_id"], etab, "android"); db.appeler(sid, a["table_id"], etab, "serveur")
    with db.moteur().begin() as c:
        c.execute(text("UPDATE appels SET date_heure_appel = :h WHERE table_id = :t AND date_heure_prise IS NULL"),
                  dict(h=db.maintenant() - timedelta(minutes=2), t=a["table_id"]))
    # 2. Table servie qui demande l'addition en espèces
    a = next(t); sid, cid = commande(a, 2); jusqu_a(cid, "servie")
    reculer("commandes", "commande_id", cid, 30, "date_heure_commande"); reculer("commandes", "commande_id", cid, 12, "date_heure_service")
    db.appeler(sid, a["table_id"], etab, "addition", "especes")
    with db.moteur().begin() as c:
        c.execute(text("UPDATE appels SET date_heure_appel = :h WHERE table_id = :t AND date_heure_prise IS NULL"),
                  dict(h=db.maintenant() - timedelta(minutes=4), t=a["table_id"]))
    # 3. Commande prête au passe
    a = next(t); _, cid = commande(a, 3); jusqu_a(cid, "prete")
    reculer("commandes", "commande_id", cid, 9, "date_heure_commande"); reculer("commandes", "commande_id", cid, 1, "date_heure_prete")
    # 4. Nouvelle commande
    a = next(t); commande(a, 6)
    # 5 et 6. Commandes en préparation depuis 3 et 7 minutes
    for m in (3, 7):
        a = next(t); _, cid = commande(a, 2); jusqu_a(cid, "en_prepa"); reculer("commandes", "commande_id", cid, m, "date_heure_commande")
    # 7 et 8. Tables servies, non encaissées, depuis 9 et 24 minutes (seuil « À vérifier » : 20 minutes par défaut)
    for m in (9, 24):
        a = next(t); _, cid = commande(a, 2); jusqu_a(cid, "servie")
        reculer("commandes", "commande_id", cid, m + 15, "date_heure_commande"); reculer("commandes", "commande_id", cid, m, "date_heure_service")
    # 9. Menu ouvert, sans commande
    a = next(t); db.ouvrir_session(a["table_id"], etab, "android")
    # 10. Addition à partager (tâche 12) : deux commandes servies à la même table, 4 puis 3 articles
    a = next(t)
    for k, m in ((4, 40), (3, 25)):
        _, cid = commande(a, k); jusqu_a(cid, "servie")
        reculer("commandes", "commande_id", cid, m, "date_heure_commande"); reculer("commandes", "commande_id", cid, 5, "date_heure_service")
    print(f"Scénario prêt pour {etab} : 10 tables utilisées (T{libres[0]['numero_table']} à T{libres[9]['numero_table']}), "
          f"addition à partager sur T{libres[9]['numero_table']}.")


if __name__ == "__main__":
    main()
