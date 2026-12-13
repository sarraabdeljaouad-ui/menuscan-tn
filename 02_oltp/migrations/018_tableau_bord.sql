-- MenuScan TN - migration 018 : tableau de bord du gérant (évolutions 2.2 de la version 2, tâche 10, D-66, PO-12)
-- Idempotente. Copies des modèles dbt app_tableau_bord_* faites par 02_oltp/copier_resultats_ml.py (D-57).
-- Ajoute aussi les jours hors saison à l'ingénierie de menu (cartes saisonnières, D-69).
SET search_path TO menuscan;

CREATE TABLE IF NOT EXISTS tb_indicateurs (
    etablissement_id VARCHAR(7) NOT NULL REFERENCES etablissements (etablissement_id),
    periode VARCHAR(10) NOT NULL CHECK (periode IN ('30j', 'ramadan')),
    ordre SMALLINT NOT NULL,
    date_debut DATE NOT NULL,
    date_fin DATE NOT NULL,
    ca_servi NUMERIC(14, 3) NOT NULL,
    commandes_servies INTEGER NOT NULL,
    articles_servis INTEGER NOT NULL,
    panier_moyen NUMERIC(12, 3),
    taux_commande NUMERIC(7, 4),
    delai_service NUMERIC(6, 1),
    ca_precedent NUMERIC(14, 3),
    commandes_precedentes INTEGER,
    panier_precedent NUMERIC(12, 3),
    delai_precedent NUMERIC(6, 1),
    sessions INTEGER NOT NULL,
    sessions_article INTEGER NOT NULL,
    sessions_avec_commande_possible INTEGER NOT NULL,
    sessions_panier INTEGER NOT NULL,
    sessions_commande INTEGER NOT NULL,
    nb_avis INTEGER NOT NULL,
    note_moyenne NUMERIC(4, 2),
    PRIMARY KEY (etablissement_id, periode)
);

CREATE TABLE IF NOT EXISTS tb_affluence (
    etablissement_id VARCHAR(7) NOT NULL REFERENCES etablissements (etablissement_id),
    jour_semaine SMALLINT NOT NULL CHECK (jour_semaine BETWEEN 1 AND 7),
    heure SMALLINT NOT NULL CHECK (heure BETWEEN 0 AND 23),
    commandes_servies INTEGER NOT NULL,
    PRIMARY KEY (etablissement_id, jour_semaine, heure)
);

CREATE TABLE IF NOT EXISTS tb_appels (
    etablissement_id VARCHAR(7) PRIMARY KEY REFERENCES etablissements (etablissement_id),
    appels INTEGER NOT NULL,
    appels_pris INTEGER NOT NULL,
    delai_moyen_min NUMERIC(8, 2),
    part_moins_3_min NUMERIC(7, 4)
);

CREATE TABLE IF NOT EXISTS tb_alertes (
    etablissement_id VARCHAR(7) NOT NULL REFERENCES etablissements (etablissement_id),
    rang SMALLINT NOT NULL CHECK (rang BETWEEN 1 AND 3),
    type_alerte VARCHAR(10) NOT NULL CHECK (type_alerte IN ('plats', 'delai', 'carte')),
    texte VARCHAR(300) NOT NULL,
    lien VARCHAR(20) NOT NULL,
    ecart NUMERIC(10, 4),
    PRIMARY KEY (etablissement_id, rang)
);

ALTER TABLE ingenierie_menu ADD COLUMN IF NOT EXISTS jours_hors_saison INTEGER NOT NULL DEFAULT 0;

INSERT INTO migrations (migration_id) VALUES ('018_tableau_bord') ON CONFLICT DO NOTHING;
