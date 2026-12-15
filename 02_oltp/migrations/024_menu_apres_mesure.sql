-- MenuScan TN - migration 024 : améliorations B2 à B5 de l'ingénierie de menu et des suggestions (évolutions 2.2 de la version 2)
-- Idempotente. Copies faites par 02_oltp/copier_resultats_ml.py :
--   ingenierie_historique   : classe K22 de chaque plat mois par mois (B2), modèle dbt app_ingenierie_menu_historique
--   ml_elasticite_categorie : élasticités prix par catégorie de la phase 7, pour la simulation de prix (B4)
--   ml_mesure_ab            : test A/B de « Souvent pris avec » côté client, une ligne par groupe de tables (B5)
-- B3 (coût de revient ancien) lit articles.date_maj_cout (migration 009), sans nouvelle table.
SET search_path TO menuscan;

CREATE TABLE IF NOT EXISTS ingenierie_historique (
    etablissement_id VARCHAR(7) NOT NULL REFERENCES etablissements (etablissement_id),
    article_id VARCHAR(9) NOT NULL,
    nom_article VARCHAR(120) NOT NULL,
    nom_categorie VARCHAR(80),
    mois DATE NOT NULL,
    quantite INTEGER NOT NULL,
    quantite_ajustee NUMERIC(10, 2) NOT NULL,
    marge_unitaire NUMERIC(10, 3),
    statut_cout VARCHAR(10) NOT NULL,
    classe VARCHAR(20) NOT NULL,
    PRIMARY KEY (article_id, mois)
);

CREATE TABLE IF NOT EXISTS ml_elasticite_categorie (
    categorie VARCHAR(60) PRIMARY KEY,
    elasticite NUMERIC(8, 4) NOT NULL,
    bas_95 NUMERIC(8, 4) NOT NULL,
    haut_95 NUMERIC(8, 4) NOT NULL,
    plats_informatifs INTEGER NOT NULL,
    lecture VARCHAR(40) NOT NULL,
    effet_hausse_5pc_sur_ca NUMERIC(8, 5),
    publie_le TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS ml_mesure_ab (
    groupe CHAR(1) PRIMARY KEY CHECK (groupe IN ('A', 'B')),
    tables INTEGER NOT NULL,
    commandes INTEGER NOT NULL,
    prises INTEGER NOT NULL,
    taux NUMERIC(6, 4),
    ecart_points NUMERIC(6, 2),
    bas_95 NUMERIC(6, 2),
    haut_95 NUMERIC(6, 2),
    campagne VARCHAR(10) NOT NULL,
    publie_le TIMESTAMP NOT NULL
);

INSERT INTO migrations (migration_id) VALUES ('024_menu_apres_mesure') ON CONFLICT DO NOTHING;
