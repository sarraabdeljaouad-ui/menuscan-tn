-- MenuScan TN - migration 025 : améliorations C2 à C4 et ajout AJ-1 (évolutions 2.2 de la version 2, jalon 5)
-- Idempotente. Copies des modèles dbt faites par 02_oltp/copier_resultats_ml.py (D-57) :
--   tb_saisons           : chaque Ramadan comparé au précédent, par établissement (C3, app_tableau_bord_saisons)
--   suggestion_carte     : plats suggérés pour une carte du soir pendant le Ramadan (C2, app_suggestion_carte)
--   prevision_affluence  : commandes attendues par jour de la semaine et par heure (C4, app_prevision_affluence)
--   prevision_evaluation : erreur de la prévision contre la prévision naïve (C4, app_prevision_evaluation)
-- journal_chaine : échecs de la chaîne de nuit, écrits par outils/signaler_echec.py (AJ-1), lus par Pilotage ML.
SET search_path TO menuscan;

CREATE TABLE IF NOT EXISTS tb_saisons (
    etablissement_id VARCHAR(7) NOT NULL REFERENCES etablissements (etablissement_id),
    annee SMALLINT NOT NULL,
    date_debut DATE NOT NULL,
    date_fin DATE NOT NULL,
    jours INTEGER NOT NULL,
    commandes_servies INTEGER NOT NULL,
    ca_servi NUMERIC(12, 3) NOT NULL,
    panier_moyen NUMERIC(10, 3),
    part_soir NUMERIC(6, 4) NOT NULL,
    commandes_par_jour NUMERIC(8, 2) NOT NULL,
    plats_en_tete TEXT,
    annee_precedente SMALLINT,
    ca_precedent NUMERIC(12, 3),
    commandes_precedentes INTEGER,
    panier_precedent NUMERIC(10, 3),
    part_soir_precedente NUMERIC(6, 4),
    commandes_par_jour_precedentes NUMERIC(8, 2),
    plats_en_tete_precedents TEXT,
    PRIMARY KEY (etablissement_id, annee)
);

CREATE TABLE IF NOT EXISTS suggestion_carte (
    etablissement_id VARCHAR(7) NOT NULL REFERENCES etablissements (etablissement_id),
    annee_ramadan SMALLINT NOT NULL,
    rang INTEGER NOT NULL,
    article_id VARCHAR(9) NOT NULL,
    nom_article VARCHAR(120) NOT NULL,
    nom_categorie VARCHAR(80),
    quantite_soir INTEGER NOT NULL,
    commandes_ramadan INTEGER NOT NULL,
    part_soir_ramadan NUMERIC(6, 4) NOT NULL,
    part_soir_hors NUMERIC(6, 4) NOT NULL,
    PRIMARY KEY (etablissement_id, rang)
);

CREATE TABLE IF NOT EXISTS prevision_affluence (
    etablissement_id VARCHAR(7) NOT NULL REFERENCES etablissements (etablissement_id),
    jour_semaine SMALLINT NOT NULL,
    heure SMALLINT NOT NULL,
    commandes_prevues NUMERIC(8, 2) NOT NULL,
    PRIMARY KEY (etablissement_id, jour_semaine, heure)
);

CREATE TABLE IF NOT EXISTS prevision_evaluation (
    etablissement_id VARCHAR(7) PRIMARY KEY REFERENCES etablissements (etablissement_id),
    date_debut DATE NOT NULL,
    date_fin DATE NOT NULL,
    jours INTEGER NOT NULL,
    commandes_par_jour NUMERIC(8, 2) NOT NULL,
    erreur_moyenne NUMERIC(8, 2) NOT NULL,
    erreur_naive NUMERIC(8, 2)
);

CREATE TABLE IF NOT EXISTS journal_chaine (
    echec_id SERIAL PRIMARY KEY,
    date_heure TIMESTAMP NOT NULL,
    dag VARCHAR(80) NOT NULL,
    tache VARCHAR(80) NOT NULL,
    execution VARCHAR(120),
    message TEXT NOT NULL
);

INSERT INTO migrations (migration_id) VALUES ('025_saisons_prevision_alertes') ON CONFLICT DO NOTHING;
