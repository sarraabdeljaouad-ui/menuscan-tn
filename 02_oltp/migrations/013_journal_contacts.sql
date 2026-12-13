-- MenuScan TN - migration 013 : journal des contacts du succès client (évolutions 2.2 de la version 2, écran E1, 13/12/2026)
-- Idempotente.
--   contacts_etablissement : chaque prise de contact avec le gérant d'un établissement, notée depuis la Vue 360 établissement.
--   Remplace le suivi dans le fichier exporté prévu par la procédure MS-DATA-PRC-001 (section 6 : date d'appel, joint,
--   suite donnée, transmis à). Le score et le mois de l'alerte sont gardés au moment du contact, pour la revue mensuelle
--   (alertes contactées sous 5 jours ouvrés, gérants joints) et pour mesurer plus tard l'effet des appels.
SET search_path TO menuscan;

CREATE TABLE IF NOT EXISTS contacts_etablissement (
    contact_id SERIAL PRIMARY KEY,
    etablissement_id VARCHAR(7) NOT NULL REFERENCES etablissements (etablissement_id),
    date_heure TIMESTAMP NOT NULL,
    auteur_id INTEGER REFERENCES utilisateurs (utilisateur_id),
    canal VARCHAR(10) NOT NULL CHECK (canal IN ('telephone', 'message', 'visite')),
    joint BOOLEAN NOT NULL,
    suite_donnee TEXT NOT NULL CHECK (length(trim(suite_donnee)) > 0),
    transmis_a VARCHAR(10) CHECK (transmis_a IN ('finance', 'technique')),
    prochaine_action DATE,
    mois_alerte DATE,                 -- mois du score en vigueur au moment du contact (NULL si aucun score)
    probabilite_alerte NUMERIC(7, 5)  -- probabilité de résiliation à ce moment
);
CREATE INDEX IF NOT EXISTS ix_contacts_etablissement ON contacts_etablissement (etablissement_id, date_heure DESC);

INSERT INTO migrations (migration_id) VALUES ('013_journal_contacts') ON CONFLICT DO NOTHING;
