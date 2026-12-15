-- MenuScan TN - migration 022 : suivi de la dérive du modèle de résiliation (évolutions 2.2 de la version 2, tâche 13, amélioration A5)
-- Idempotente. Copies de ml.suivi_derive et ml.derive_variables (publiées par la chaîne de nuit, scorer_resiliation.py),
-- faites par 02_oltp/copier_resultats_ml.py. Page Pilotage ML : carte « AUC glissante sur 3 mois » et dérive des variables.
SET search_path TO menuscan;

CREATE TABLE IF NOT EXISTS ml_suivi_derive (
    mois_observe DATE PRIMARY KEY,
    etablissements INTEGER NOT NULL,
    resiliations INTEGER NOT NULL,
    auc_mois NUMERIC(5, 3),
    resiliations_fenetre INTEGER,
    auc_glissante NUMERIC(5, 3),
    bas_95 NUMERIC(5, 3),
    haut_95 NUMERIC(5, 3),
    statut VARCHAR(20) NOT NULL CHECK (statut IN ('Conforme', 'À surveiller', 'Revue à avancer', 'Non calculable')),
    seuil NUMERIC(4, 2) NOT NULL,
    version_modele VARCHAR(40) NOT NULL,
    publie_le TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS ml_derive_variables (
    mois_observe DATE NOT NULL,
    variable VARCHAR(40) NOT NULL,
    psi NUMERIC(7, 4) NOT NULL CHECK (psi >= 0),
    niveau VARCHAR(10) NOT NULL CHECK (niveau IN ('stable', 'modérée', 'forte')),
    publie_le TIMESTAMP NOT NULL,
    PRIMARY KEY (mois_observe, variable)
);

INSERT INTO migrations (migration_id) VALUES ('022_suivi_derive') ON CONFLICT DO NOTHING;
