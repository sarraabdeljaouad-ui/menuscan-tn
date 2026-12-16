-- MenuScan TN - migration 015 : historique des scores de résiliation (évolutions 2.2 de la version 2, tâche 6, amélioration A2)
-- Idempotente. Copie de ml.score_historique (3 derniers mois, même modèle), faite par 02_oltp/copier_resultats_ml.py.
-- Sert à repérer les nouvelles alertes et les bonds de risque dans la page Établissements à risque et la Vue 360.
SET search_path TO menuscan;

CREATE TABLE IF NOT EXISTS ml_score_historique (
    etablissement_id VARCHAR(7) NOT NULL REFERENCES etablissements (etablissement_id),
    mois_observe DATE NOT NULL,
    probabilite NUMERIC(7, 5) NOT NULL CHECK (probabilite BETWEEN 0 AND 1),
    rang INTEGER NOT NULL,
    alerte BOOLEAN NOT NULL,
    publie_le TIMESTAMP NOT NULL,
    PRIMARY KEY (etablissement_id, mois_observe)
);

INSERT INTO migrations (migration_id) VALUES ('015_historique_scores') ON CONFLICT DO NOTHING;
