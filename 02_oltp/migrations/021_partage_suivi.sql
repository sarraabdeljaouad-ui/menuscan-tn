-- MenuScan TN - migration 021 : suivi du partage d'une addition (évolutions 2.2 de la version 2, tâche 12 bis)
-- Idempotente. Corrige le comptage des parts d'un partage « par personne » : une commande entièrement réglée
-- sortait du calcul et ses parts n'étaient plus comptées (part 2 sur 3 proposée deux fois).
-- partage_id : identifiant du partage (encaissement qui l'a commencé), commun à toutes ses parts.
-- libere_table : vrai sur les lignes de l'encaissement qui a libéré la table, le partage suivant repart de zéro.
-- Les règlements déjà enregistrés sont considérés comme des partages terminés.
SET search_path TO menuscan;

ALTER TABLE reglements ADD COLUMN IF NOT EXISTS partage_id VARCHAR(14);
ALTER TABLE reglements ADD COLUMN IF NOT EXISTS libere_table BOOLEAN NOT NULL DEFAULT FALSE;
UPDATE reglements SET partage_id = encaissement_id, libere_table = TRUE WHERE partage_id IS NULL;
ALTER TABLE reglements ALTER COLUMN partage_id SET NOT NULL;
CREATE INDEX IF NOT EXISTS ix_reglements_table ON reglements (table_id, reglement_id);

INSERT INTO migrations (migration_id) VALUES ('021_partage_suivi') ON CONFLICT DO NOTHING;
