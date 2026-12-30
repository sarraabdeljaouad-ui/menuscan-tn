-- MenuScan TN - migration 012 : mode de paiement annoncé par le client (mise en ligne, décision D-52, 02/12/2026)
-- Idempotente.
--   appels.mode_souhaite : en demandant l'addition, le client peut annoncer comment il paiera (espèces, carte bancaire,
--                          ticket restaurant). Le serveur apporte le terminal ou la monnaie, et ce mode est coché d'avance
--                          à l'encaissement. Il reste modifiable : le mode enregistré (commandes.mode_reglement) est celui
--                          réellement reçu par le serveur, c'est lui que compte la clôture de caisse.
--                          Table propre à l'application : ni l'ingestion, ni dbt, ni l'entrepôt ne la lisent.
SET search_path TO menuscan;

ALTER TABLE appels ADD COLUMN IF NOT EXISTS mode_souhaite VARCHAR(20)
    CHECK (mode_souhaite IN ('especes', 'carte_bancaire', 'ticket_restaurant'));

INSERT INTO migrations (migration_id) VALUES ('012_mode_souhaite') ON CONFLICT DO NOTHING;
