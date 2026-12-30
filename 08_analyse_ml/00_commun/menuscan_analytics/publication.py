"""publication.py : écriture des résultats dans le schéma ml de l'entrepôt, puis contrôles.

Les tables données sont remplacées dans UNE transaction (toutes par le notebook 04, seulement les scores et les
candidats par la chaîne Airflow) : en cas d'erreur, rien n'est modifié et Power BI garde
la publication précédente. Chaque publication laisse une ligne par table dans ml.journal_publication.
"""
from __future__ import annotations

from datetime import datetime

import pandas as pd
from sqlalchemy import text

from . import chargement, config

SCRIPT_DDL = config.RACINE / "00_commun" / "sql" / "01_schema_ml.sql"
ORDRE = ["score_resiliation", "score_historique", "candidat_commande", "regle_association", "recommandation_plat",
         "elasticite_categorie", "registre_modele", "suivi_derive", "derive_variables",
         "groupe_temoin", "mesure_temoin", "mesure_ab"]
# Tables publiées seulement par la chaîne de nuit (scorer_resiliation.py, nouvelles fonctions amélioration A2 et tâche 13) : hors du contrôle P8,
# qui suit aussi la publication complète du notebook 04
NUIT = ["score_historique", "suivi_derive", "derive_variables", "groupe_temoin", "mesure_temoin", "mesure_ab"]


def creer_schema() -> None:
    """Crée le schéma ml et ses tables s'ils n'existent pas (script idempotent)."""
    with chargement.moteur().begin() as c:
        c.execute(text(SCRIPT_DDL.read_text(encoding="utf-8")))


def publier(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Vide puis remplit chaque table ml.<nom> avec le DataFrame donné, dans une seule transaction.

    Renvoie le journal de cette publication (une ligne par table).
    """
    inconnues = set(tables) - set(ORDRE)
    if inconnues:
        raise ValueError(f"tables inconnues : {sorted(inconnues)}")
    creer_schema()
    horodatage = datetime.now().replace(microsecond=0)
    journal = []
    with chargement.moteur().begin() as c:
        for nom in ORDRE:
            if nom not in tables:
                continue
            df = tables[nom].assign(publie_le=horodatage)
            c.execute(text(f"delete from ml.{nom}"))
            df.to_sql(nom, c, schema="ml", if_exists="append", index=False, method="multi", chunksize=500)
            journal.append({"publie_le": horodatage, "nom_table": nom, "lignes": len(df), "statut": "OK",
                            "message": None})
        pd.DataFrame(journal).to_sql("journal_publication", c, schema="ml", if_exists="append", index=False)
    return pd.DataFrame(journal)


CONTROLES = [
    ("P1", "Scores : un par établissement actif au 31/12/2026",
     "select (select count(*) from ml.score_resiliation) - (select count(*) from marts.dim_etablissement "
     "where date_mise_en_service <= '2026-12-31' and (date_resiliation is null or date_resiliation > '2026-12-31'))"),
    ("P2", "Scores : établissements inconnus de dim_etablissement",
     "select count(*) from ml.score_resiliation s left join marts.dim_etablissement e using (etablissement_id) "
     "where e.etablissement_id is null"),
    ("P3", "Scores : alertes = 10 % arrondi au supérieur",
     "select count(*) filter (where alerte) - ceil(0.10 * count(*)) from ml.score_resiliation"),
    ("P4", "Recommandations : établissements hors formule Pro en décembre 2026",
     "select count(distinct r.etablissement_id) from ml.recommandation_plat r "
     "join marts.fait_abonnement_mensuel a on a.etablissement_id = r.etablissement_id and a.mois = '2026-12-01' "
     "join marts.dim_formule f using (formule_id) where f.nom_formule <> 'Pro'"),
    ("P5", "Recommandations : plat recommandé absent de la carte actuelle",
     "select count(*) from ml.recommandation_plat r where not exists (select 1 from marts.dim_article a "
     "where a.etablissement_id = r.etablissement_id and a.nom_article = r.plat_recommande and a.est_prix_actuel)"),
    ("P6", "Candidats : établissements qui ne sont pas en formule Essentiel en décembre 2026",
     "select count(*) from ml.candidat_commande c join marts.fait_abonnement_mensuel a "
     "on a.etablissement_id = c.etablissement_id and a.mois = '2026-12-01' join marts.dim_formule f using (formule_id) "
     "where f.nom_formule <> 'Essentiel'"),
    ("P7", "Élasticités : intervalle qui ne contient pas l'estimation",
     "select count(*) from ml.elasticite_categorie where elasticite not between bas_95 and haut_95"),
    ("P8", "Journal : tables jamais publiées",
     "select count(*) from unnest(array[" + ", ".join(f"'{t}'" for t in ORDRE if t not in NUIT) + "]) t(nom) "
     "where not exists (select 1 from ml.journal_publication j where j.nom_table = t.nom)"),
    ("P9", "Suivi de la dérive : AUC glissante hors de son intervalle à 95 %",
     "select count(*) from ml.suivi_derive where auc_glissante not between bas_95 and haut_95"),
    ("P10", "Suivi de la dérive : mois de test absent (si le suivi est publié)",
     "select case when count(*) = 0 then 0 else (select count(*) from generate_series('2025-12-01'::date, '2026-11-01'::date, "
     "interval '1 month') g(m) where not exists (select 1 from ml.suivi_derive s where s.mois_observe = g.m)) end "
     "from ml.suivi_derive"),
    ("P11", "Groupe témoin : mois où les témoins ne font pas 20 % des alertes (arrondi au plus proche)",
     "select count(*) from (select mois_observe, count(*) filter (where groupe = 'temoin') t, count(*) n "
     "from ml.groupe_temoin group by mois_observe) g where t <> floor(0.20 * n + 0.5)"),
    ("P12", "Test A/B : taux hors de 0 à 1, ou prises plus nombreuses que les commandes",
     "select count(*) from ml.mesure_ab where taux not between 0 and 1 or prises > commandes"),
]


def controler() -> pd.DataFrame:
    """Contrôles après publication : chaque requête doit renvoyer 0."""
    lignes = []
    with chargement.moteur().connect() as c:
        for code, libelle, sql in CONTROLES:
            v = c.execute(text(sql)).scalar()
            lignes.append({"code": code, "controle": libelle, "valeur": v, "statut": "OK" if v == 0 else "ÉCART"})
    return pd.DataFrame(lignes)
