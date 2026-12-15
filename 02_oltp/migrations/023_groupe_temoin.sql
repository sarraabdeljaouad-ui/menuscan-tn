-- MenuScan TN - migration 023 : groupe témoin des alertes de résiliation (évolutions 2.2 de la version 2, amélioration A4, PO-13)
-- Idempotente. Copies de ml.groupe_temoin et ml.mesure_temoin (publiées par la chaîne de nuit, scorer_resiliation.py),
-- faites par 02_oltp/copier_resultats_ml.py. Chaque mois, 20 % des alertes sont tirées au hasard : à ne pas appeler ce mois-là.
-- Établissements à risque et Vue 360 : mention « Groupe témoin », et Pilotage ML : mesure de l'écart (campagne simulée).
SET search_path TO menuscan;

CREATE TABLE IF NOT EXISTS ml_groupe_temoin (
    etablissement_id VARCHAR(7) NOT NULL REFERENCES etablissements (etablissement_id),
    mois_observe DATE NOT NULL,
    probabilite NUMERIC(7, 5) NOT NULL,
    groupe VARCHAR(7) NOT NULL CHECK (groupe IN ('temoin', 'contact')),
    publie_le TIMESTAMP NOT NULL,
    PRIMARY KEY (etablissement_id, mois_observe)
);

CREATE TABLE IF NOT EXISTS ml_mesure_temoin (
    periode VARCHAR(40) PRIMARY KEY,
    mois_observe DATE,
    alertes_contact INTEGER NOT NULL,
    resiliations_contact INTEGER NOT NULL,
    alertes_temoin INTEGER NOT NULL,
    resiliations_temoin INTEGER NOT NULL,
    taux_contact NUMERIC(6, 4),
    taux_temoin NUMERIC(6, 4),
    ecart_points NUMERIC(6, 2),
    bas_95 NUMERIC(6, 2),
    haut_95 NUMERIC(6, 2),
    campagne VARCHAR(10) NOT NULL,
    publie_le TIMESTAMP NOT NULL
);

INSERT INTO migrations (migration_id) VALUES ('023_groupe_temoin') ON CONFLICT DO NOTHING;
