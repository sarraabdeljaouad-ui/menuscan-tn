-- MenuScan TN - migration 014 : indicateurs de la Vue 360 établissement (évolutions 2.2 de la version 2, écran E1, décision D-57)
-- Idempotente. Les trois tables sont des copies du schéma application de l'entrepôt (modèles dbt app_vue360_*),
-- faites par 02_oltp/copier_resultats_ml.py dans la même transaction que les résultats ML : l'application ne lit jamais
-- l'entrepôt et ne recalcule aucun indicateur (règle R1). Chaque copie est notée dans ml_copie.
SET search_path TO menuscan;

CREATE TABLE IF NOT EXISTS vue360_etablissement (
    etablissement_id VARCHAR(7) PRIMARY KEY REFERENCES etablissements (etablissement_id),
    nom_etablissement TEXT NOT NULL,
    ville TEXT,
    formule_actuelle_id VARCHAR(5),
    formule_actuelle TEXT,
    prix_mensuel_ht NUMERIC(10, 3),
    formule_inclut_commande BOOLEAN,
    periodicite_facturation TEXT,
    date_signature DATE,
    date_mise_en_service DATE,
    nom_canal TEXT,
    nb_tables INTEGER,
    statut_etablissement TEXT,
    date_resiliation DATE,
    date_debut DATE NOT NULL,
    date_fin DATE NOT NULL,
    nb_mois INTEGER NOT NULL,
    sessions INTEGER NOT NULL,
    tables_jours INTEGER NOT NULL,
    k12_sessions_table_jour NUMERIC(10, 4),
    k12_parc NUMERIC(10, 4),
    sessions_formule_commande INTEGER NOT NULL,
    k13_taux_commande NUMERIC(6, 4),
    k13_parc_formule NUMERIC(6, 4),
    factures_emises INTEGER NOT NULL,
    factures_payees_retard INTEGER NOT NULL,
    factures_impayees INTEGER NOT NULL,
    k17_taux_retard NUMERIC(6, 4),
    k17_taux_retard_parc NUMERIC(6, 4),
    tickets INTEGER NOT NULL,
    tickets_resolus INTEGER NOT NULL,
    k18_delai_median_h NUMERIC(8, 1),
    k18_satisfaction NUMERIC(4, 2),
    k18_satisfaction_parc NUMERIC(4, 2)
);

CREATE TABLE IF NOT EXISTS vue360_usage_mensuel (
    etablissement_id VARCHAR(7) NOT NULL REFERENCES etablissements (etablissement_id),
    mois DATE NOT NULL,
    sessions INTEGER NOT NULL,
    sessions_avec_commande INTEGER NOT NULL,
    PRIMARY KEY (etablissement_id, mois)
);

CREATE TABLE IF NOT EXISTS vue360_historique (
    etablissement_id VARCHAR(7) NOT NULL REFERENCES etablissements (etablissement_id),
    date_evenement DATE NOT NULL,
    type_evenement VARCHAR(12) NOT NULL CHECK (type_evenement IN ('signature', 'formule', 'facture', 'ticket', 'resiliation')),
    libelle TEXT NOT NULL,
    alerte BOOLEAN NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_vue360_historique ON vue360_historique (etablissement_id, date_evenement DESC);

INSERT INTO migrations (migration_id) VALUES ('014_vue360') ON CONFLICT DO NOTHING;
