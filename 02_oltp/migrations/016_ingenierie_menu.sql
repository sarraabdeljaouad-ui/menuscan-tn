-- MenuScan TN - migration 016 : ingénierie de menu (évolutions 2.2 de la version 2, tâche 8, B1, décisions D-62 et D-67)
-- Idempotente. Copie de application.app_ingenierie_menu (calculée par dbt, D-57), faite par 02_oltp/copier_resultats_ml.py.
-- Une ligne par article des établissements en formule Pro, avec sa classe K22 sur les N derniers jours, jours de rupture exclus.
SET search_path TO menuscan;

CREATE TABLE IF NOT EXISTS ingenierie_menu (
    etablissement_id VARCHAR(7) NOT NULL REFERENCES etablissements (etablissement_id),
    article_id VARCHAR(9) NOT NULL,
    nom_article VARCHAR(120) NOT NULL,
    nom_categorie VARCHAR(80),
    statut_article VARCHAR(10),
    date_debut DATE NOT NULL,
    date_fin DATE NOT NULL,
    nb_jours INTEGER NOT NULL,
    vues_fiche INTEGER NOT NULL,
    commandes INTEGER NOT NULL,
    quantite INTEGER NOT NULL,
    jours_rupture INTEGER NOT NULL,
    jours_disponibles INTEGER NOT NULL,
    quantite_ajustee NUMERIC(12, 2) NOT NULL,
    ca_ttc NUMERIC(14, 3) NOT NULL,
    statut_cout VARCHAR(10) NOT NULL CHECK (statut_cout IN ('saisi', 'estimé', 'sans coût')),
    cout_revient NUMERIC(10, 3),
    marge_ttc NUMERIC(14, 3),
    marge_unitaire NUMERIC(10, 3),
    nb_plats INTEGER,
    seuil_popularite NUMERIC(12, 2),
    seuil_marge_unitaire NUMERIC(10, 3),
    classe VARCHAR(20) CHECK (classe IN ('Vedette', 'Cheval de labour', 'Énigme', 'Poids mort')),
    PRIMARY KEY (article_id)
);
CREATE INDEX IF NOT EXISTS ix_ingenierie_menu_etab ON ingenierie_menu (etablissement_id);

INSERT INTO migrations (migration_id) VALUES ('016_ingenierie_menu') ON CONFLICT DO NOTHING;
