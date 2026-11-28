-- MenuScan TN - migration 011 : registre des modèles dans l'application (T8.2, page Pilotage ML de l'espace MenuScan)
-- Idempotente. Copie de ml.registre_modele de l'entrepôt, remplie par 02_oltp/copier_resultats_ml.py.
SET search_path TO menuscan;

CREATE TABLE IF NOT EXISTS ml_registre_modele (
    modele TEXT NOT NULL,
    version TEXT NOT NULL,
    algorithme TEXT NOT NULL,
    mesure TEXT NOT NULL,
    valeur NUMERIC(10, 5),
    bas_95 NUMERIC(10, 5),
    haut_95 NUMERIC(10, 5),
    decision TEXT,
    publie_le TIMESTAMP NOT NULL,
    PRIMARY KEY (modele, version, mesure)
);

INSERT INTO migrations (migration_id) VALUES ('011_registre_ml') ON CONFLICT DO NOTHING;
