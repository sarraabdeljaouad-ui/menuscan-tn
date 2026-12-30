-- MenuScan TN - phase 3 : schéma raw de menuscan_dwh, journal des chargements et rejets. Idempotent.
CREATE SCHEMA IF NOT EXISTS raw;

CREATE SEQUENCE IF NOT EXISTS raw.seq_lot;

-- Un enregistrement par fichier et par lancement de ingerer.py
CREATE TABLE IF NOT EXISTS raw.chargements (
    chargement_id BIGSERIAL PRIMARY KEY,
    lot_id BIGINT NOT NULL,
    fichier TEXT NOT NULL,                 -- chemin relatif à donnees_brutes/
    table_cible TEXT NOT NULL,
    format TEXT NOT NULL,
    empreinte_sha256 CHAR(64) NOT NULL,
    octets BIGINT NOT NULL,
    lignes_lues INTEGER,                   -- enregistrements lus dans le fichier (hors en-tête)
    lignes_ecrites INTEGER,                -- lignes insérées dans la table cible
    lignes_rejetees INTEGER,               -- lignes envoyées dans raw.rejets
    debut TIMESTAMPTZ NOT NULL,
    fin TIMESTAMPTZ,
    duree_s NUMERIC(10, 3),
    statut TEXT NOT NULL CHECK (statut IN ('charge', 'recharge', 'deja_charge', 'echec')),
    message TEXT
);
CREATE INDEX IF NOT EXISTS ix_chargements_fichier ON raw.chargements (fichier, empreinte_sha256);

-- Lignes illisibles (nombre de colonnes inattendu, JSON invalide) : gardées telles quelles, jamais perdues
CREATE TABLE IF NOT EXISTS raw.rejets (
    rejet_id BIGSERIAL PRIMARY KEY,
    lot_id BIGINT NOT NULL,
    fichier TEXT NOT NULL,
    ligne INTEGER NOT NULL,
    motif TEXT NOT NULL,
    contenu TEXT,
    date_rejet TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Nouvelles fonctions (D-63, prolonge D-35) : tables de l'application utiles à l'analyse, copiées par ingerer_application.py.
-- Instantané complet à chaque copie (la table est vidée puis remplie). Tout en texte, comme le reste de raw.
-- Créées vides ici pour que dbt fonctionne même sans copie (démonstration mensuelle, intégration continue).
-- Minimisation : ni identifiant de compte (auteur, serveur, gérant), ni commentaire libre des clients.
CREATE TABLE IF NOT EXISTS raw.extractions_application (
    extraction_id BIGSERIAL PRIMARY KEY,
    lot_id BIGINT NOT NULL,
    table_source TEXT NOT NULL,            -- table de menuscan_app (schéma menuscan)
    table_cible TEXT NOT NULL,             -- table de raw
    lignes INTEGER,
    empreinte_sha256 CHAR(64),             -- empreinte des données copiées (CSV), pour voir si elles ont changé
    debut TIMESTAMPTZ NOT NULL,
    fin TIMESTAMPTZ,
    statut TEXT NOT NULL CHECK (statut IN ('copie', 'echec')),
    message TEXT
);
CREATE TABLE IF NOT EXISTS raw.application_contacts (
    _lot_id BIGINT NOT NULL, _extrait_le TIMESTAMPTZ NOT NULL,
    contact_id TEXT, etablissement_id TEXT, date_heure TEXT, canal TEXT, joint TEXT, suite_donnee TEXT,
    transmis_a TEXT, prochaine_action TEXT, mois_alerte TEXT, probabilite_alerte TEXT);
CREATE TABLE IF NOT EXISTS raw.application_ruptures (
    _lot_id BIGINT NOT NULL, _extrait_le TIMESTAMPTZ NOT NULL,
    article_id TEXT, jour TEXT, date_heure TEXT);
CREATE TABLE IF NOT EXISTS raw.application_couts_revient (
    _lot_id BIGINT NOT NULL, _extrait_le TIMESTAMPTZ NOT NULL,
    article_id TEXT, cout_revient TEXT, date_maj_cout TEXT);
CREATE TABLE IF NOT EXISTS raw.application_appels (
    _lot_id BIGINT NOT NULL, _extrait_le TIMESTAMPTZ NOT NULL,
    appel_id TEXT, etablissement_id TEXT, table_id TEXT, session_id TEXT, motif TEXT, mode_souhaite TEXT,
    date_heure_appel TEXT, date_heure_prise TEXT);
CREATE TABLE IF NOT EXISTS raw.application_avis (
    _lot_id BIGINT NOT NULL, _extrait_le TIMESTAMPTZ NOT NULL,
    commande_id TEXT, etablissement_id TEXT, table_id TEXT, note TEXT, date_heure TEXT);

-- Tâche 10 (nouvelles fonctions) : cartes saisonnières (migration 017), pour « Hors saison » et « À regarder cette semaine »
CREATE TABLE IF NOT EXISTS raw.application_cartes (
    _lot_id BIGINT NOT NULL, _extrait_le TIMESTAMPTZ NOT NULL,
    carte_id TEXT, etablissement_id TEXT, nom TEXT, date_debut TEXT, date_fin TEXT);
CREATE TABLE IF NOT EXISTS raw.application_articles_carte (
    _lot_id BIGINT NOT NULL, _extrait_le TIMESTAMPTZ NOT NULL,
    carte_id TEXT, article_id TEXT);

-- Tâche 12 (nouvelles fonctions) : règlements partagés et transferts de table (migration 020)
CREATE TABLE IF NOT EXISTS raw.application_reglements (
    _lot_id BIGINT NOT NULL, _extrait_le TIMESTAMPTZ NOT NULL,
    reglement_id TEXT, encaissement_id TEXT, etablissement_id TEXT, table_id TEXT, commande_id TEXT, ligne_id TEXT,
    quantite TEXT, montant TEXT, mode_reglement TEXT, partage TEXT, part_numero TEXT, parts_total TEXT, date_heure_reglement TEXT);
CREATE TABLE IF NOT EXISTS raw.application_transferts (
    _lot_id BIGINT NOT NULL, _extrait_le TIMESTAMPTZ NOT NULL,
    transfert_id TEXT, etablissement_id TEXT, table_source TEXT, table_cible TEXT, nb_commandes TEXT, date_heure_transfert TEXT);
-- Tâche 12 bis : identifiant du partage et libération de la table (migration 021)
ALTER TABLE raw.application_reglements ADD COLUMN IF NOT EXISTS partage_id TEXT;
ALTER TABLE raw.application_reglements ADD COLUMN IF NOT EXISTS libere_table TEXT;
