-- MenuScan TN - migration 017 : cartes saisonnières, horaires de visibilité et allergènes
-- (évolutions 2.2 de la version 2, tâche 9, C1, décisions D-69, PO-10 et PO-11 tranchés le 13/12/2026). Idempotente.
--   cartes          : carte programmée par le gérant (Ramadan, été...) avec ses dates, saisies et jamais calculées (D-69)
--   articles_carte  : articles d'une carte. Un article rattaché à au moins une carte n'est visible que pendant ses dates.
--                     Un article rattaché à aucune carte est permanent. Les prix ne changent pas (DQ-06 intact).
--   articles.heure_debut, heure_fin : horaires de visibilité dans la journée (vides = toute la journée).
--                     Une fin plus tôt que le début passe minuit (22 h à 2 h).
--   articles.allergenes : liste fermée des 14 allergènes de l'UE (PO-10). Vide (NULL) = non renseigné,
--                     liste vide = aucun des 14. Le client voit « non renseigné, demandez au serveur » si NULL.
SET search_path TO menuscan;

CREATE TABLE IF NOT EXISTS cartes (
    carte_id SERIAL PRIMARY KEY,
    etablissement_id VARCHAR(7) NOT NULL REFERENCES etablissements (etablissement_id),
    nom VARCHAR(40) NOT NULL CHECK (length(trim(nom)) > 0),
    date_debut DATE NOT NULL,
    date_fin DATE NOT NULL,
    cree_le TIMESTAMP NOT NULL,
    CHECK (date_fin >= date_debut)
);
CREATE INDEX IF NOT EXISTS ix_cartes_etablissement ON cartes (etablissement_id, date_debut);

CREATE TABLE IF NOT EXISTS articles_carte (
    carte_id INTEGER NOT NULL REFERENCES cartes (carte_id) ON DELETE CASCADE,
    article_id VARCHAR(9) NOT NULL REFERENCES articles (article_id),
    PRIMARY KEY (carte_id, article_id)
);

ALTER TABLE articles ADD COLUMN IF NOT EXISTS heure_debut TIME;
ALTER TABLE articles ADD COLUMN IF NOT EXISTS heure_fin TIME;
ALTER TABLE articles ADD COLUMN IF NOT EXISTS allergenes VARCHAR(20)[];
ALTER TABLE articles DROP CONSTRAINT IF EXISTS ck_articles_horaires;
ALTER TABLE articles ADD CONSTRAINT ck_articles_horaires
    CHECK ((heure_debut IS NULL) = (heure_fin IS NULL) AND (heure_debut IS NULL OR heure_debut <> heure_fin));
ALTER TABLE articles DROP CONSTRAINT IF EXISTS ck_articles_allergenes;
ALTER TABLE articles ADD CONSTRAINT ck_articles_allergenes CHECK (allergenes <@ ARRAY['gluten', 'crustaces', 'oeufs',
    'poissons', 'arachides', 'soja', 'lait', 'fruits_a_coque', 'celeri', 'moutarde', 'sesame', 'sulfites', 'lupin',
    'mollusques']::VARCHAR(20)[]);

INSERT INTO migrations (migration_id) VALUES ('017_menu_saisonnier') ON CONFLICT DO NOTHING;
