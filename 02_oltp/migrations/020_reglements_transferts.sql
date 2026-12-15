-- MenuScan TN - migration 020 : règlements partagés et transferts de table (évolutions 2.2 de la version 2, tâche 12, E8)
-- Idempotente. Une addition peut se régler en plusieurs fois (un seul, par personne, par article) : chaque encaissement
-- est réparti sur les commandes qu'il règle, une ligne par commande (et par ligne de commande pour un partage par article).
-- commandes.mode_reglement et commandes.date_heure_reglement sont gardés : remplis quand la commande est entièrement
-- réglée (mode = celui qui a réglé le plus gros montant). La table de faits et les mesures Power BI ne changent donc pas.
SET search_path TO menuscan;

CREATE TABLE IF NOT EXISTS reglements (
    reglement_id SERIAL PRIMARY KEY,
    encaissement_id VARCHAR(14) NOT NULL,
    etablissement_id VARCHAR(7) NOT NULL REFERENCES etablissements (etablissement_id),
    table_id VARCHAR(8) NOT NULL REFERENCES tables_salle (table_id),
    commande_id VARCHAR(10) NOT NULL REFERENCES commandes (commande_id),
    ligne_id VARCHAR(10) REFERENCES lignes_commande (ligne_id),
    quantite SMALLINT CHECK (quantite > 0),
    montant NUMERIC(10,3) NOT NULL CHECK (montant > 0),
    mode_reglement VARCHAR(20) NOT NULL CHECK (mode_reglement IN ('especes', 'carte_bancaire', 'ticket_restaurant')),
    partage VARCHAR(12) NOT NULL CHECK (partage IN ('un_seul', 'par_personne', 'par_article')),
    part_numero SMALLINT,
    parts_total SMALLINT,
    date_heure_reglement TIMESTAMP NOT NULL,
    CHECK ((partage = 'par_article') = (ligne_id IS NOT NULL)),
    CHECK ((partage = 'par_personne') = (parts_total IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS ix_reglements_commande ON reglements (commande_id);

CREATE TABLE IF NOT EXISTS transferts_table (
    transfert_id SERIAL PRIMARY KEY,
    etablissement_id VARCHAR(7) NOT NULL REFERENCES etablissements (etablissement_id),
    table_source VARCHAR(8) NOT NULL REFERENCES tables_salle (table_id),
    table_cible VARCHAR(8) NOT NULL REFERENCES tables_salle (table_id),
    nb_commandes SMALLINT NOT NULL,
    date_heure_transfert TIMESTAMP NOT NULL,
    CHECK (table_source <> table_cible)
);

INSERT INTO migrations (migration_id) VALUES ('020_reglements_transferts') ON CONFLICT DO NOTHING;
