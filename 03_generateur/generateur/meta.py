# -*- coding: utf-8 -*-
"""Dictionnaire de données MenuScan TN : description, grain, colonnes (description, type SQL), clés."""
# colonne : (description, type PostgreSQL)
META = {
"dim_calendrier": ("Dimension date du 01/01/2024 au 31/12/2026, reprise du référentiel TuniShop (jours fériés tunisiens, Ramadan), avec périodes d'activité propres à la restauration.", "1 ligne = 1 jour", "date", {
    "date": ("Date (AAAA-MM-JJ), clé.", "DATE"), "annee": ("Année.", "SMALLINT"), "trimestre": ("Trimestre (1-4).", "SMALLINT"),
    "mois": ("Mois (1-12).", "SMALLINT"), "nom_mois": ("Nom du mois en français.", "VARCHAR(12)"), "semaine_iso": ("Semaine ISO.", "SMALLINT"),
    "jour_semaine": ("1 = lundi ... 7 = dimanche.", "SMALLINT"), "nom_jour": ("Nom du jour.", "VARCHAR(10)"),
    "est_weekend": ("Samedi ou dimanche.", "BOOLEAN"), "est_jour_ferie": ("Jour férié national ou religieux (dates religieuses indicatives).", "BOOLEAN"),
    "nom_jour_ferie": ("Libellé du jour férié.", "VARCHAR(60)"), "est_ramadan": ("Jour du mois de Ramadan (dates indicatives).", "BOOLEAN"),
    "periode_activite": ("normale, ete (juillet-août), ramadan, aid_el_fitr.", "VARCHAR(15)")}, {}),
"ref_villes": ("Villes couvertes par MenuScan, avec date d'ouverture commerciale.", "1 ligne = 1 ville", "ville_id", {
    "ville_id": ("Identifiant (V01-V08).", "CHAR(3)"), "ville": ("Nom de la ville.", "VARCHAR(40)"), "gouvernorat": ("Gouvernorat.", "VARCHAR(30)"),
    "region": ("Grande région.", "VARCHAR(20)"), "est_cotiere": ("Ville côtière (saison d'été plus forte).", "BOOLEAN"),
    "poids_marche": ("Poids de la ville dans la prospection (somme = 1).", "NUMERIC(4,2)"),
    "date_ouverture_commerciale": ("Date à partir de laquelle MenuScan démarche cette ville.", "DATE")}, {}),
"formules": ("Formules d'abonnement (prix simulés, voir README).", "1 ligne = 1 formule", "formule_id", {
    "formule_id": ("Identifiant (FRM01-FRM03).", "CHAR(5)"), "nom_formule": ("Essentiel, Commande ou Pro.", "VARCHAR(20)"),
    "prix_mensuel_ht": ("Prix mensuel HT (DT).", "NUMERIC(10,3)"), "inclut_commande": ("Commande depuis la table incluse.", "BOOLEAN"),
    "inclut_statistiques": ("Statistiques, plats recommandés et menu en 3 langues inclus.", "BOOLEAN"),
    "description": ("Contenu de la formule.", "VARCHAR(200)"), "prix_annuel_ht": ("Prix annuel HT (10 mois payés pour 12).", "NUMERIC(10,3)"),
    "frais_mise_en_place_ht": ("Frais de mise en place HT, facturés une fois à la signature (DT).", "NUMERIC(10,3)")}, {}),
"canaux_acquisition": ("Canaux d'acquisition des établissements clients.", "1 ligne = 1 canal", "canal_id", {
    "canal_id": ("Identifiant (CAN01-CAN05).", "CHAR(5)"), "nom_canal": ("Libellé.", "VARCHAR(40)"), "type_canal": ("en_ligne, terrain, recommandation, evenement.", "VARCHAR(20)"),
    "taux_conversion_cible": ("Taux de conversion prospect -> client visé par le métier.", "NUMERIC(4,2)")}, {}),
"campagnes_marketing": ("Campagnes marketing (publicité en ligne, tournées terrain, parrainage, salons ; noms fictifs).", "1 ligne = 1 campagne", "campagne_id", {
    "campagne_id": ("Identifiant (CMP001...).", "VARCHAR(6)"), "canal_id": ("FK canaux_acquisition.", "CHAR(5)"), "nom_campagne": ("Libellé.", "VARCHAR(80)"),
    "date_debut": ("Début (inclus).", "DATE"), "date_fin": ("Fin (incluse).", "DATE"),
    "budget_prevu": ("Budget prévu (DT TTC) ; vide pour le parrainage (coût = mois offerts).", "NUMERIC(10,3)"),
    "ville_id_cible": ("Ville ciblée (tournées terrain), sinon vide.", "CHAR(3)")}, {"canal_id": "canaux_acquisition", "ville_id_cible": "ref_villes"}),
"marketing_depenses_quotidiennes": ("Dépenses et résultats marketing par campagne et par jour.", "1 ligne = 1 campagne x 1 jour", "depense_id", {
    "depense_id": ("Identifiant (DEP00001...).", "VARCHAR(8)"), "campagne_id": ("FK campagnes_marketing.", "VARCHAR(6)"), "date": ("Jour.", "DATE"),
    "depense_ttc": ("Dépense du jour (DT TTC). Parrainage : valeur des mois offerts ce jour-là.", "NUMERIC(10,3)"),
    "impressions": ("Impressions (canaux en ligne seulement).", "INTEGER"), "clics": ("Clics (canaux en ligne seulement).", "INTEGER"),
    "nb_prospects": ("Prospects créés ce jour pour cette campagne (réconcilié avec prospects).", "INTEGER")}, {"campagne_id": "campagnes_marketing"}),
"prospects": ("Prospects (cafés et restaurants démarchés), convertis ou non. Données fictives.", "1 ligne = 1 prospect", "prospect_id", {
    "prospect_id": ("Identifiant (PRS00001...).", "VARCHAR(8)"), "date_contact": ("Premier contact.", "DATE"), "canal_id": ("FK canaux_acquisition.", "CHAR(5)"),
    "campagne_id": ("Campagne d'origine (FK).", "VARCHAR(6)"), "ville_id": ("FK ref_villes.", "CHAR(3)"),
    "type_etablissement": ("cafe, salon_de_the, restaurant, fast_food.", "VARCHAR(15)"), "nom_etablissement": ("Enseigne fictive.", "VARCHAR(60)"),
    "telephone": ("Mobile du gérant (+216XXXXXXXX).", "VARCHAR(12)"), "statut_prospect": ("converti, perdu, en_cours.", "VARCHAR(10)"),
    "date_conversion": ("Date de signature si converti.", "DATE"), "etablissement_id": ("Établissement créé si converti (FK).", "VARCHAR(7)"),
    "parrain_etablissement_id": ("Établissement parrain (canal parrainage).", "VARCHAR(7)"), "motif_perte": ("Motif si perdu.", "VARCHAR(30)")},
    {"canal_id": "canaux_acquisition", "campagne_id": "campagnes_marketing", "ville_id": "ref_villes"}),
"etablissements": ("Établissements clients de MenuScan (cafés, salons de thé, restaurants, snacks). Noms et personnes fictifs.", "1 ligne = 1 établissement", "etablissement_id", {
    "etablissement_id": ("Identifiant (ETB0001...).", "VARCHAR(7)"), "nom_etablissement": ("Enseigne fictive.", "VARCHAR(60)"),
    "type_etablissement": ("cafe, salon_de_the, restaurant, fast_food.", "VARCHAR(15)"), "ville_id": ("FK ref_villes.", "CHAR(3)"),
    "gerant_prenom": ("Prénom du gérant.", "VARCHAR(30)"), "gerant_nom": ("Nom du gérant.", "VARCHAR(30)"),
    "telephone": ("Mobile au format E.164 (+216XXXXXXXX).", "VARCHAR(12)"), "email": ("Email (domaine fictif exemple.tn), vide si non communiqué.", "VARCHAR(80)"),
    "canal_id": ("Canal d'acquisition (FK).", "CHAR(5)"), "campagne_id": ("Campagne d'acquisition (FK).", "VARCHAR(6)"), "prospect_id": ("Prospect d'origine (FK).", "VARCHAR(8)"),
    "date_signature": ("Signature du contrat (facture de mise en place).", "DATE"), "date_mise_en_service": ("Menu en ligne et QR codes posés.", "DATE"),
    "nb_tables": ("Nombre de tables équipées d'un QR code.", "SMALLINT"), "formule_initiale_id": ("Formule à la signature (FK).", "CHAR(5)"),
    "formule_actuelle_id": ("Formule à la date d'arrêté ou à la résiliation (FK).", "CHAR(5)"),
    "periodicite_facturation": ("mensuelle ou annuelle.", "VARCHAR(10)"), "statut_etablissement": ("actif ou resilie.", "VARCHAR(8)"),
    "date_resiliation": ("Fin d'abonnement (dernier jour du mois), vide si actif.", "DATE"),
    "motif_resiliation": ("Motif déclaré par le gérant.", "VARCHAR(40)")},
    {"ville_id": "ref_villes", "canal_id": "canaux_acquisition", "campagne_id": "campagnes_marketing", "prospect_id": "prospects",
     "formule_initiale_id": "formules", "formule_actuelle_id": "formules"}),
"abonnements": ("Périodes d'abonnement : une ligne par formule successive (SCD2 de l'abonnement).", "1 ligne = 1 établissement x 1 formule x 1 période", "abonnement_id", {
    "abonnement_id": ("Identifiant (ABN00001...).", "VARCHAR(8)"), "etablissement_id": ("FK etablissements.", "VARCHAR(7)"), "formule_id": ("FK formules.", "CHAR(5)"),
    "date_debut": ("Début (inclus).", "DATE"), "date_fin": ("Fin (incluse), vide si en cours.", "DATE"), "periodicite": ("mensuelle ou annuelle.", "VARCHAR(10)"),
    "prix_mensuel_ht": ("Prix mensuel HT de la formule (DT).", "NUMERIC(10,3)"),
    "type_mouvement": ("nouveau, montee_gamme, descente_gamme.", "VARCHAR(15)"), "motif_fin": ("changement_formule, resiliation ; vide si en cours.", "VARCHAR(20)")},
    {"etablissement_id": "etablissements", "formule_id": "formules"}),
"factures": ("Factures émises par MenuScan : mise en place, abonnements mensuels et annuels.", "1 ligne = 1 facture", "facture_id", {
    "facture_id": ("Identifiant (FAC000001...).", "VARCHAR(9)"), "etablissement_id": ("FK etablissements.", "VARCHAR(7)"),
    "abonnement_id": ("Abonnement facturé (FK).", "VARCHAR(8)"), "type_facture": ("mise_en_place, abonnement_mensuel, abonnement_annuel.", "VARCHAR(20)"),
    "periode_debut": ("Début de la période facturée.", "DATE"), "periode_fin": ("Fin de la période facturée.", "DATE"), "date_emission": ("Émission.", "DATE"),
    "montant_ht": ("Montant HT avant remise (DT).", "NUMERIC(10,3)"), "remise_ht": ("Remise HT (DT).", "NUMERIC(10,3)"),
    "motif_remise": ("mois_offert_parrainage, sinon vide.", "VARCHAR(30)"), "montant_net_ht": ("HT - remise.", "NUMERIC(10,3)"),
    "montant_tva": ("TVA 19 % sur le net HT.", "NUMERIC(10,3)"), "montant_ttc": ("Net HT + TVA.", "NUMERIC(10,3)"),
    "date_echeance": ("Émission + 15 jours.", "DATE"), "statut_facture": ("payee, payee_en_retard, impayee, en_attente, soldee_par_remise.", "VARCHAR(20)")},
    {"etablissement_id": "etablissements", "abonnement_id": "abonnements"}),
"paiements": ("Encaissements et tentatives de paiement des factures.", "1 ligne = 1 tentative ou 1 encaissement", "paiement_id", {
    "paiement_id": ("Identifiant (PAY000001...).", "VARCHAR(9)"), "facture_id": ("FK factures.", "VARCHAR(9)"), "etablissement_id": ("FK etablissements.", "VARCHAR(7)"),
    "date_paiement": ("Horodatage (heure de Tunis).", "TIMESTAMP"), "mode_paiement": ("virement, especes, cheque, paiement_mobile.", "VARCHAR(16)"),
    "montant_ttc": ("Montant (DT).", "NUMERIC(10,3)"), "statut_paiement": ("reussi ou echoue.", "VARCHAR(7)"),
    "code_erreur": ("Code d'échec (paiement mobile).", "VARCHAR(20)"), "numero_tentative": ("Rang de la tentative pour la facture.", "SMALLINT")},
    {"facture_id": "factures", "etablissement_id": "etablissements"}),
"tickets_support": ("Demandes au support de MenuScan.", "1 ligne = 1 ticket", "ticket_id", {
    "ticket_id": ("Identifiant (TCK00001...).", "VARCHAR(8)"), "etablissement_id": ("FK etablissements.", "VARCHAR(7)"),
    "date_ouverture": ("Ouverture (heure de Tunis).", "TIMESTAMP"),
    "categorie": ("formation, bug_application, impression_qr, modification_menu, facturation, demande_fonctionnalite.", "VARCHAR(25)"),
    "canal_contact": ("telephone, whatsapp, email.", "VARCHAR(10)"), "delai_resolution_heures": ("Délai de résolution (heures).", "NUMERIC(8,1)"),
    "date_resolution": ("Résolution, vide si ouvert.", "TIMESTAMP"), "statut_ticket": ("resolu ou ouvert.", "VARCHAR(7)"),
    "note_satisfaction": ("Note 1-5 donnée par le gérant (vide si non répondu).", "SMALLINT")}, {"etablissement_id": "etablissements"}),
"categories_menu": ("Catégories du menu de chaque établissement.", "1 ligne = 1 catégorie d'un menu", "categorie_id", {
    "categorie_id": ("Identifiant (CAT00001...).", "VARCHAR(8)"), "etablissement_id": ("FK etablissements.", "VARCHAR(7)"),
    "nom_categorie": ("Libellé (Boissons chaudes, Plats...).", "VARCHAR(30)"), "ordre_affichage": ("Ordre dans le menu.", "SMALLINT")},
    {"etablissement_id": "etablissements"}),
"articles": ("Articles des menus (plats, boissons), vue à la date d'arrêté.", "1 ligne = 1 article d'un menu", "article_id", {
    "article_id": ("Identifiant (ART000001...).", "VARCHAR(9)"), "etablissement_id": ("FK etablissements.", "VARCHAR(7)"),
    "categorie_id": ("FK categories_menu.", "VARCHAR(8)"), "nom_article": ("Libellé.", "VARCHAR(40)"), "date_ajout": ("Ajout au menu.", "DATE"),
    "date_retrait": ("Retrait du menu, vide si encore proposé.", "DATE"), "prix_actuel_ttc": ("Dernier prix TTC (DT).", "NUMERIC(10,3)"),
    "statut_article": ("propose ou retire.", "VARCHAR(8)")}, {"etablissement_id": "etablissements", "categorie_id": "categories_menu"}),
"articles_prix_historique": ("Historique des prix des articles (SCD2).", "1 ligne = 1 article x 1 période de prix", "prix_id", {
    "prix_id": ("Identifiant (PRX000001...).", "VARCHAR(9)"), "article_id": ("FK articles.", "VARCHAR(9)"), "date_debut": ("Début (inclus).", "DATE"),
    "date_fin": ("Fin (incluse), vide = en vigueur.", "DATE"), "prix_ttc": ("Prix TTC affiché au menu (DT).", "NUMERIC(10,3)"),
    "motif_changement": ("creation, revision_annuelle, hausse_cout_cafe, repositionnement.", "VARCHAR(20)"),
    "est_prix_actuel": ("Ligne en vigueur à la date d'arrêté.", "BOOLEAN")}, {"article_id": "articles"}),
"tables_salle": ("Tables équipées d'un QR code.", "1 ligne = 1 table", "table_id", {
    "table_id": ("Identifiant (TBL00001...).", "VARCHAR(8)"), "etablissement_id": ("FK etablissements.", "VARCHAR(7)"),
    "numero_table": ("Numéro dans la salle.", "SMALLINT"), "zone": ("salle, terrasse, etage.", "VARCHAR(8)"), "capacite": ("Places.", "SMALLINT"),
    "qr_code_id": ("Identifiant du QR imprimé.", "VARCHAR(7)"), "date_installation": ("Pose du QR code.", "DATE")}, {"etablissement_id": "etablissements"}),
"sessions": ("Visites du menu numérique : une session commence au scan du QR code. Reconstituée à partir des événements.", "1 ligne = 1 session (1 scan)", "session_id", {
    "session_id": ("Identifiant (SES0000001...).", "VARCHAR(10)"), "etablissement_id": ("FK etablissements.", "VARCHAR(7)"), "table_id": ("FK tables_salle.", "VARCHAR(8)"),
    "debut_session": ("Scan du QR (heure de Tunis).", "TIMESTAMP"), "fin_session": ("Dernier événement (heure de Tunis).", "TIMESTAMP"),
    "appareil": ("android ou ios.", "VARCHAR(8)"), "langue": ("fr, ar, en (en : formule Pro seulement).", "CHAR(2)"),
    "nb_articles_vus": ("Fiches article ouvertes.", "SMALLINT"), "a_ajoute_panier": ("Au moins un ajout au panier.", "BOOLEAN"),
    "a_commande": ("Session terminée par une commande.", "BOOLEAN"), "nb_evenements": ("Nombre d'événements.", "SMALLINT")},
    {"etablissement_id": "etablissements", "table_id": "tables_salle"}),
"evenements": ("Journal de navigation du menu (tracking). Fichiers mensuels dans donnees_reference/evenements/.", "1 ligne = 1 événement", "evenement_id", {
    "evenement_id": ("Identifiant (EVT000000001...).", "VARCHAR(12)"), "session_id": ("FK sessions.", "VARCHAR(10)"), "etablissement_id": ("FK etablissements.", "VARCHAR(7)"),
    "horodatage": ("Heure de Tunis.", "TIMESTAMP"),
    "type_evenement": ("scan_qr, vue_menu, vue_article, ajout_panier, retrait_panier, commande_envoyee, appel_serveur.", "VARCHAR(20)"),
    "article_id": ("Article concerné (vue, panier), sinon vide.", "VARCHAR(9)"), "quantite": ("Quantité (panier), sinon vide.", "SMALLINT")},
    {"session_id": "sessions", "etablissement_id": "etablissements", "article_id": "articles"}),
"commandes": ("Commandes passées depuis la table (formules Commande et Pro).", "1 ligne = 1 commande", "commande_id", {
    "commande_id": ("Identifiant (CMD0000001...).", "VARCHAR(10)"), "session_id": ("Session d'origine (FK).", "VARCHAR(10)"),
    "etablissement_id": ("FK etablissements.", "VARCHAR(7)"), "table_id": ("FK tables_salle.", "VARCHAR(8)"),
    "date_heure_commande": ("Envoi de la commande (heure de Tunis).", "TIMESTAMP"), "statut_commande": ("servie ou annulee.", "VARCHAR(8)"),
    "date_heure_service": ("Service à table, vide si annulée.", "TIMESTAMP"), "nb_lignes": ("Nombre de lignes.", "SMALLINT"),
    "nb_articles": ("Somme des quantités.", "SMALLINT"), "montant_total_ttc": ("Somme des lignes (DT TTC).", "NUMERIC(10,3)"),
    "mode_reglement": ("especes, carte_bancaire, ticket_restaurant (réglé sur place), vide si annulée.", "VARCHAR(20)"),
    "motif_annulation": ("article_indisponible, sinon vide.", "VARCHAR(25)")},
    {"session_id": "sessions", "etablissement_id": "etablissements", "table_id": "tables_salle"}),
"lignes_commande": ("Lignes des commandes.", "1 ligne = 1 article dans 1 commande", "ligne_id", {
    "ligne_id": ("Identifiant (LIG0000001...).", "VARCHAR(10)"), "commande_id": ("FK commandes.", "VARCHAR(10)"), "article_id": ("FK articles.", "VARCHAR(9)"),
    "quantite": ("Quantité (> 0).", "SMALLINT"), "prix_unitaire_ttc": ("Prix en vigueur à la date de commande (DT).", "NUMERIC(10,3)"),
    "montant_ligne_ttc": ("Quantité x prix unitaire.", "NUMERIC(10,3)")}, {"commande_id": "commandes", "article_id": "articles"}),
}
ORDRE = ["dim_calendrier", "ref_villes", "formules", "canaux_acquisition", "campagnes_marketing", "marketing_depenses_quotidiennes", "prospects",
         "etablissements", "abonnements", "factures", "paiements", "tickets_support", "categories_menu", "articles", "articles_prix_historique",
         "tables_salle", "sessions", "evenements", "commandes", "lignes_commande"]
