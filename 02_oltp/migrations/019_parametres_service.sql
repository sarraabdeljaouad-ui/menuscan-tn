-- MenuScan TN - migration 019 : paramètres du service par établissement (évolutions 2.2 de la version 2, tâche 11, E7, D-59)
-- Idempotente. seuil_a_verifier_min : une table servie et non encaissée depuis plus de ce nombre de minutes
-- passe dans « À vérifier » de la file du serveur. Sans ligne pour un établissement, l'application prend 20 minutes.
SET search_path TO menuscan;

CREATE TABLE IF NOT EXISTS parametres_etablissement (
    etablissement_id VARCHAR(7) PRIMARY KEY REFERENCES etablissements (etablissement_id),
    seuil_a_verifier_min SMALLINT NOT NULL DEFAULT 20 CHECK (seuil_a_verifier_min BETWEEN 5 AND 120),
    date_maj TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO migrations (migration_id) VALUES ('019_parametres_service') ON CONFLICT DO NOTHING;
