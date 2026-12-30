# Dictionnaire des KPI

> Page générée par `outils/dictionnaire_kpi.py` depuis l'onglet `4_KPI` du référentiel (`00_cadrage/4-Gouvernance des données/1-Referentiel Donnees et KPI.xlsx`). Ne pas la modifier à la main : corriger le référentiel puis relancer le script. Les emplacements (modèles dbt, écrans, pages et mesures Power BI, modules ML) sont relevés dans le code par le code Kxx.

28 indicateurs. Toute modification d'une définition passe par le registre des décisions.

## Vue d'ensemble

| Code | Indicateur | Domaine | Grain | Fréquence | Propriétaire | Power BI | Application |
|---|---|---|---|---|---|---|---|
| [K01](#k01) | Établissements actifs | Revenu | Parc à une date | Quotidienne | Direction générale | oui | non |
| [K02](#k02) | MRR | Revenu | Parc à une date | Mensuelle | Direction générale | oui | non |
| [K03](#k03) | ARR | Revenu | Parc à une date | Mensuelle | Direction générale | oui | non |
| [K04](#k04) | Mouvements de MRR | Revenu | Mois × type de mouvement | Mensuelle | Direction générale | oui | non |
| [K05](#k05) | Taux de résiliation mensuel | Rétention | Mois | Mensuelle | Succès client | oui | non |
| [K06](#k06) | Rétention de cohorte | Rétention | Cohorte trimestrielle × ancienneté en mois | Mensuelle | Direction générale | oui | non |
| [K07](#k07) | Taux de conversion des prospects | Acquisition | Prospect | Hebdomadaire | Commercial | oui | non |
| [K08](#k08) | Délai de signature | Acquisition | Prospect signé | Mensuelle | Commercial | oui | non |
| [K09](#k09) | Coût d'acquisition (CAC) | Acquisition | Canal × période | Mensuelle | Marketing | oui | non |
| [K10](#k10) | Valeur vie client | Acquisition | Parc | Trimestrielle | Marketing | oui | non |
| [K11](#k11) | Coût par clic et taux de clic | Acquisition | Campagne × jour | Quotidienne | Marketing | oui | non |
| [K12](#k12) | Sessions par table et par jour | Usage | Établissement × jour de service | Quotidienne | Succès client | oui | oui |
| [K13](#k13) | Taux de commande | Usage | Session | Quotidienne | Produit et technique | oui | oui |
| [K14](#k14) | Panier moyen | Activité en salle | Commande servie | Quotidienne | Gérants | oui | oui |
| [K15](#k15) | Taux d'annulation | Activité en salle | Commande | Quotidienne | Gérants | oui | non |
| [K16](#k16) | Chiffre d'affaires facturé et encaissé | Facturation | Facture / paiement | Quotidienne | Finance | oui | non |
| [K17](#k17) | Retards et impayés | Facturation | Facture | Hebdomadaire | Finance | oui | oui |
| [K18](#k18) | Délai de résolution et satisfaction | Support | Ticket | Hebdomadaire | Succès client | oui | oui |
| [K19](#k19) | Score de risque de résiliation | Rétention | Établissement × mois | Mensuelle | Succès client | oui | oui |
| [K20](#k20) | Entonnoir en salle détaillé | Usage | Session | Quotidienne | Produit et technique | oui | oui |
| [K21](#k21) | Marge brute estimée et taux de coût | Activité en salle | Ligne de commande servie | Quotidienne | Gérants | oui | non |
| [K22](#k22) | Classement des plats (ingénierie de menu) | Activité en salle | Établissement × plat | Mensuelle | Gérants | oui | oui |
| [K23](#k23) | Effet du Ramadan | Activité en salle | Commande servie × type de jour | Annuelle | Gérants | oui | oui |
| [K24](#k24) | Précision du score de risque (AUC glissante) | Rétention | Mois observé | Mensuelle | Succès client | non | oui |
| [K25](#k25) | Dérive des variables du score (PSI) | Rétention | Variable × mois observé | Mensuelle | Succès client | non | oui |
| [K26](#k26) | Effet des appels sur la résiliation (groupe témoin) | Rétention | Alerte (établissement × mois) | Mensuelle | Succès client | non | oui |
| [K27](#k27) | Taux de prise des suggestions « Souvent pris avec » (test A/B) | Activité en salle | Commande | Mensuelle | Produit et technique | non | oui |
| [K28](#k28) | Erreur de la prévision d'affluence | Activité en salle | Établissement × jour | Quotidienne | Gérants | non | oui |

## K01

**Établissements actifs** · Revenu · besoin BM-01 · propriétaire Direction générale

| | |
|---|---|
| Définition | Établissements ayant un abonnement en cours à la date |
| Formule | COUNT(abonnement_id) où date_debut ≤ d ≤ COALESCE(date_fin, d) |
| Unité | Nombre |
| Grain | Parc à une date |
| Règle de période | Établissements actifs à la date d ; arrêté au 31/12/2026 (PO-06) |
| Dimensions d'analyse | Date, ville, type, formule, canal |
| Fréquence | Quotidienne |
| Sources | abonnements |
| Filtres | Abonnements dont date_debut ≤ 31/12/2026 (règle PO-06) |
| Valeur de contrôle | 265 au 31/12/2026 |
| Modèles dbt | – |
| Écrans de l'application | – |
| Pages Power BI | Startup · TB-1 · Croissance |
| Mesures Power BI | K01 Établissements actifs, K01 Établissements actifs A-1, K01 Établissements actifs évolution A-1 |
| Modules ML | – |

Valeurs attendues de la recette Power BI (table `Recette`) :

| Ligne | Mesure | Filtre | Attendu |
|---|---|---|---|
| R01 | K01 Établissements actifs | 31/12/2026 | 265 |
| R50 | K01 Établissements actifs A-1 | 31/12/2026 | 162 |

## K02

**MRR** · Revenu · besoin BM-01, BM-02 · propriétaire Direction générale

| | |
|---|---|
| Définition | Revenu récurrent mensuel : somme des prix mensuels HT des abonnements en cours |
| Formule | SUM(prix_mensuel_ht) des abonnements actifs à d |
| Unité | DT HT |
| Grain | Parc à une date |
| Règle de période | Abonnements en cours à la date d ; changements datés après l'arrêté exclus (PO-06) |
| Dimensions d'analyse | Date, ville, type, formule, canal |
| Fréquence | Mensuelle |
| Sources | abonnements |
| Filtres | Changements de formule datés après l'arrêté exclus (PO-06) |
| Valeur de contrôle | 8 510 au 31/12/2026 |
| Modèles dbt | – |
| Écrans de l'application | – |
| Pages Power BI | Startup · TB-1 · Croissance, Startup · TB-4 · Pilotage ML |
| Mesures Power BI | K02 MRR, K02 MRR A-1, K02 MRR évolution A-1 |
| Modules ML | – |

Valeurs attendues de la recette Power BI (table `Recette`) :

| Ligne | Mesure | Filtre | Attendu |
|---|---|---|---|
| R02 | K02 MRR (DT HT) | 31/12/2026 | 8510 |
| R03 | K02 MRR (DT HT) | 31/12/2025 | 5125 |
| R51 | K02 MRR A-1 (DT HT) | 31/12/2026 | 5125 |

## K03

**ARR** · Revenu · besoin BM-01 · propriétaire Direction générale

| | |
|---|---|
| Définition | Revenu récurrent annuel |
| Formule | 12 × K02 |
| Unité | DT HT |
| Grain | Parc à une date |
| Règle de période | Comme K02 |
| Dimensions d'analyse | Date |
| Fréquence | Mensuelle |
| Sources | abonnements |
| Filtres | Comme K02 |
| Valeur de contrôle | 102 120 au 31/12/2026 |
| Modèles dbt | – |
| Écrans de l'application | – |
| Pages Power BI | Startup · TB-1 · Croissance |
| Mesures Power BI | K03 ARR |
| Modules ML | – |

Valeurs attendues de la recette Power BI (table `Recette`) :

| Ligne | Mesure | Filtre | Attendu |
|---|---|---|---|
| R04 | K03 ARR (DT HT) | 31/12/2026 | 102120 |

## K04

**Mouvements de MRR** · Revenu · besoin BM-02 · propriétaire Direction générale

| | |
|---|---|
| Définition | Variation de MRR par type : nouveau, expansion (montée de gamme), contraction (descente), perte (résiliation) |
| Formule | Δ prix_mensuel_ht entre deux périodes consécutives, selon type_mouvement et motif_fin |
| Unité | DT HT |
| Grain | Mois × type de mouvement |
| Règle de période | Mois civil ; écart entre deux mois consécutifs |
| Dimensions d'analyse | Mois, formule, canal |
| Fréquence | Mensuelle |
| Sources | abonnements |
| Filtres | Aucun |
| Valeur de contrôle | Montées 2026 : +520 DT |
| Modèles dbt | – |
| Écrans de l'application | – |
| Pages Power BI | Startup · TB-1 · Croissance, Startup · TB-2 · Rétention |
| Mesures Power BI | K04 MRR nouveau, K04 MRR expansion, K04 MRR contraction, K04 MRR perdu, K04 Variation nette du MRR, K04 Variation nette du MRR A-1, K04 Variation nette du MRR écart A-1 |
| Modules ML | – |

Valeurs attendues de la recette Power BI (table `Recette`) :

| Ligne | Mesure | Filtre | Attendu |
|---|---|---|---|
| R05 | K04 MRR nouveau | 2026 | 4990 |
| R06 | K04 MRR expansion | 2026 | 520 |
| R07 | K04 MRR contraction | 2026 | -20 |
| R08 | K04 MRR perdu | 2026 | -2105 |

## K05

**Taux de résiliation mensuel** · Rétention · besoin BM-01, BM-08 · propriétaire Succès client

| | |
|---|---|
| Définition | Résiliations du mois rapportées aux établissements actifs au 1er du mois |
| Formule | COUNT(date_resiliation dans le mois) / K01 au 1er du mois |
| Unité | % |
| Grain | Mois |
| Règle de période | Mois civil ; dénominateur : actifs au 1er du mois |
| Dimensions d'analyse | Mois, formule, canal, type, ville |
| Fréquence | Mensuelle |
| Sources | etablissements |
| Filtres | Aucun |
| Valeur de contrôle | 3,09 % (moyenne 2026) |
| Modèles dbt | – |
| Écrans de l'application | – |
| Pages Power BI | Startup · TB-2 · Rétention, Startup · TB-3 · Acquisition |
| Mesures Power BI | K05 Taux de résiliation mensuel, K05 Taux de résiliation mensuel A-1, K05 Taux de résiliation mensuel écart A-1 |
| Modules ML | – |

Valeurs attendues de la recette Power BI (table `Recette`) :

| Ligne | Mesure | Filtre | Attendu |
|---|---|---|---|
| R10 | K05 Taux de résiliation mensuel | 2026 | 0.0309194 |

## K06

**Rétention de cohorte** · Rétention · besoin BM-03 · propriétaire Direction générale

| | |
|---|---|
| Définition | Part d'une cohorte de mise en service encore active après n mois |
| Formule | COUNT(actifs à mise_en_service + n mois) / COUNT(cohorte) |
| Unité | % |
| Grain | Cohorte trimestrielle × ancienneté en mois |
| Règle de période | Cohorte du trimestre de mise en service, suivie mois par mois |
| Dimensions d'analyse | Cohorte (trimestre), n |
| Fréquence | Mensuelle |
| Sources | etablissements |
| Filtres | Cohortes ayant au moins n mois d'ancienneté |
| Valeur de contrôle | 2025-T1 : 63,0 % à 12 mois |
| Modèles dbt | – |
| Écrans de l'application | – |
| Pages Power BI | Startup · TB-2 · Rétention |
| Mesures Power BI | K06 Rétention de cohorte, K06 Rétention à 12 mois des cohortes A-1 |
| Modules ML | – |

Valeurs attendues de la recette Power BI (table `Recette`) :

| Ligne | Mesure | Filtre | Attendu |
|---|---|---|---|
| R11 | K06 Rétention à 12 mois | cohorte T1 2025 | 0.6296296 |

## K07

**Taux de conversion des prospects** · Acquisition · besoin BM-04 · propriétaire Commercial

| | |
|---|---|
| Définition | Prospects convertis rapportés aux prospects contactés |
| Formule | COUNT(statut_prospect = converti) / COUNT(prospect_id) |
| Unité | % |
| Grain | Prospect |
| Règle de période | Prospects créés sur la période filtrée (2024 à 2026) |
| Dimensions d'analyse | Date de contact, canal, campagne, ville |
| Fréquence | Hebdomadaire |
| Sources | prospects |
| Filtres | Prospects en cours exclus du dénominateur dans les analyses de cohorte |
| Valeur de contrôle | 17,9 % (2024-2026) |
| Modèles dbt | fait_prospect |
| Écrans de l'application | – |
| Pages Power BI | Startup · TB-3 · Acquisition |
| Mesures Power BI | K07 Taux de conversion des prospects, K07 Taux de conversion des prospects A-1, K07 Taux de conversion des prospects écart A-1 |
| Modules ML | – |

Valeurs attendues de la recette Power BI (table `Recette`) :

| Ligne | Mesure | Filtre | Attendu |
|---|---|---|---|
| R12 | K07 Taux de conversion des prospects | 2024-2026 | 0.1794301 |

## K08

**Délai de signature** · Acquisition · besoin BM-04 · propriétaire Commercial

| | |
|---|---|
| Définition | Jours entre le premier contact et la signature |
| Formule | MEDIAN(date_conversion - date_contact) |
| Unité | Jours |
| Grain | Prospect signé |
| Règle de période | Signatures de la période filtrée ; médiane en jours |
| Dimensions d'analyse | Canal, ville |
| Fréquence | Mensuelle |
| Sources | prospects |
| Filtres | Prospects convertis |
| Valeur de contrôle | À mesurer |
| Modèles dbt | fait_prospect |
| Écrans de l'application | – |
| Pages Power BI | Startup · TB-3 · Acquisition |
| Mesures Power BI | K08 Délai de signature médian, K08 Délai de signature médian A-1, K08 Délai de signature médian écart A-1 |
| Modules ML | – |

Valeurs attendues de la recette Power BI (table `Recette`) :

| Ligne | Mesure | Filtre | Attendu |
|---|---|---|---|
| R13 | K08 Délai de signature médian (j) | 2024-2026 | 18 |

## K09

**Coût d'acquisition (CAC)** · Acquisition · besoin BM-06 · propriétaire Marketing

| | |
|---|---|
| Définition | Dépenses marketing rapportées aux établissements signés |
| Formule | SUM(depense_ttc) / COUNT(etablissements signés) |
| Unité | DT TTC |
| Grain | Canal × période |
| Règle de période | Dépenses et signatures de la même période |
| Dimensions d'analyse | Canal, campagne, année |
| Fréquence | Mensuelle |
| Sources | marketing_depenses_quotidiennes, campagnes_marketing, etablissements |
| Filtres | Même période pour dépenses et signatures |
| Valeur de contrôle | Parrainage 17,3 ; salons 110,5 |
| Modèles dbt | – |
| Écrans de l'application | – |
| Pages Power BI | Startup · TB-3 · Acquisition |
| Mesures Power BI | K09 CAC, K09 CAC A-1, K09 CAC évolution A-1 |
| Modules ML | – |

Valeurs attendues de la recette Power BI (table `Recette`) :

| Ligne | Mesure | Filtre | Attendu |
|---|---|---|---|
| R14 | K09 CAC Parrainage | 2024-2026 | 15.3571429 |
| R15 | K09 CAC Salons professionnels | 2024-2026 | 110.5263158 |

## K10

**Valeur vie client** · Acquisition · besoin BM-06 · propriétaire Marketing

| | |
|---|---|
| Définition | Revenu attendu d'un établissement sur sa durée de vie |
| Formule | Revenu mensuel moyen par établissement / K05 |
| Unité | DT HT |
| Grain | Parc |
| Règle de période | Année civile pour le panier et le taux de résiliation |
| Dimensions d'analyse | Canal, formule |
| Fréquence | Trimestrielle |
| Sources | abonnements, etablissements |
| Filtres | Aucun |
| Valeur de contrôle | 32,11 / 3,09 % ≈ 1 039 DT |
| Modèles dbt | – |
| Écrans de l'application | – |
| Pages Power BI | Startup · TB-3 · Acquisition |
| Mesures Power BI | K10 Valeur vie client, K10 Valeur vie client par canal, K10 Valeur vie client A-1, K10 Valeur vie client évolution A-1 |
| Modules ML | – |

Valeurs attendues de la recette Power BI (table `Recette`) :

| Ligne | Mesure | Filtre | Attendu |
|---|---|---|---|
| R16 | K10 Valeur vie client | 2026 | 1025.74 |

## K11

**Coût par clic et taux de clic** · Acquisition · besoin BM-07 · propriétaire Marketing

| | |
|---|---|
| Définition | Efficacité des campagnes en ligne |
| Formule | SUM(depense_ttc) / SUM(clics) ; SUM(clics) / SUM(impressions) |
| Unité | DT, % |
| Grain | Campagne × jour |
| Règle de période | Jours de diffusion dans la période filtrée |
| Dimensions d'analyse | Campagne, canal, jour |
| Fréquence | Quotidienne |
| Sources | marketing_depenses_quotidiennes |
| Filtres | Canaux en ligne (CAN01, CAN02) |
| Valeur de contrôle | À mesurer |
| Modèles dbt | – |
| Écrans de l'application | – |
| Pages Power BI | Startup · TB-3 · Acquisition |
| Mesures Power BI | K11 Coût par clic, K11 Taux de clic, K11 Coût par clic A-1, K11 Coût par clic évolution A-1, K11 Taux de clic A-1, K11 Taux de clic écart A-1 |
| Modules ML | – |

Valeurs attendues de la recette Power BI (table `Recette`) :

| Ligne | Mesure | Filtre | Attendu |
|---|---|---|---|
| R17 | K11 Coût par clic | 2026 | 0.1164094 |
| R18 | K11 Taux de clic | 2026 | 0.0153677 |

## K12

**Sessions par table et par jour** · Usage · besoin BM-09 · propriétaire Succès client

| | |
|---|---|
| Définition | Intensité d'usage du QR code par un établissement |
| Formule | COUNT(session_id) / (nb_tables × jours de service) |
| Unité | Nombre |
| Grain | Établissement × jour de service |
| Règle de période | Jours de service de l'établissement dans la période (bornes de la mesure Power BI) |
| Dimensions d'analyse | Établissement, mois |
| Fréquence | Quotidienne |
| Sources | sessions, etablissements |
| Filtres | Jours entre mise en service et résiliation |
| Valeur de contrôle | À mesurer |
| Modèles dbt | app_vue360_etablissement |
| Écrans de l'application | Vue 360 établissement |
| Pages Power BI | – |
| Mesures Power BI | K12 Sessions par table et par jour, K12 Sessions par table et par jour A-1, K12 Sessions par table et par jour évolution A-1 |
| Modules ML | – |

Valeurs attendues de la recette Power BI (table `Recette`) :

| Ligne | Mesure | Filtre | Attendu |
|---|---|---|---|
| R19 | K12 Sessions par table et par jour | 2026 | 0.1281513 |

## K13

**Taux de commande** · Usage · besoin BM-12 · propriétaire Produit et technique

| | |
|---|---|
| Définition | Sessions qui aboutissent à une commande |
| Formule | COUNT(a_commande) / COUNT(session_id) |
| Unité | % |
| Grain | Session |
| Règle de période | Sessions de la période ; dénominateur : formules avec commande, au jour de la session |
| Dimensions d'analyse | Formule, type, langue, appareil |
| Fréquence | Quotidienne |
| Sources | sessions, abonnements |
| Filtres | Formules Commande et Pro |
| Valeur de contrôle | Commande 60,0 % ; Pro 66,5 % |
| Modèles dbt | app_tableau_bord, app_vue360_etablissement, fait_session |
| Écrans de l'application | Tableau de bord (gérant), Vue 360 établissement |
| Pages Power BI | Etablissement · TB-6 · Menu |
| Mesures Power BI | K13 Taux de commande, K13 Taux de commande A-1, K13 Taux de commande écart A-1 |
| Modules ML | – |

Valeurs attendues de la recette Power BI (table `Recette`) :

| Ligne | Mesure | Filtre | Attendu |
|---|---|---|---|
| R20 | K13 Taux de commande | formule Commande | 0.599943 |
| R21 | K13 Taux de commande | formule Pro | 0.6654206 |

## K14

**Panier moyen** · Activité en salle · besoin BM-14 · propriétaire Gérants

| | |
|---|---|
| Définition | Montant moyen d'une commande servie |
| Formule | SUM(montant_total_ttc) / COUNT(commande_id) |
| Unité | DT TTC |
| Grain | Commande servie |
| Règle de période | Commandes servies de la période. Application : 30 jours glissants jusqu'à la veille, Ramadan, aujourd'hui |
| Dimensions d'analyse | Établissement, type, date |
| Fréquence | Quotidienne |
| Sources | commandes |
| Filtres | statut_commande = servie |
| Valeur de contrôle | 23,44 (2024-2026) |
| Modèles dbt | app_tableau_bord |
| Écrans de l'application | Tableau de bord (gérant) |
| Pages Power BI | Etablissement · TB-5 · Activité |
| Mesures Power BI | K14 Panier moyen, K14 Panier moyen A-1, K14 Panier moyen évolution A-1 |
| Modules ML | – |

Valeurs attendues de la recette Power BI (table `Recette`) :

| Ligne | Mesure | Filtre | Attendu |
|---|---|---|---|
| R22 | K14 Panier moyen (DT TTC) | 2024-2026 | 23.4379617 |
| R53 | K14 Panier moyen A-1 (DT TTC) | 2026 | 23.8482203 |

## K15

**Taux d'annulation** · Activité en salle · besoin BM-14 · propriétaire Gérants

| | |
|---|---|
| Définition | Commandes annulées rapportées aux commandes |
| Formule | COUNT(statut_commande = annulee) / COUNT(commande_id) |
| Unité | % |
| Grain | Commande |
| Règle de période | Commandes de la période filtrée |
| Dimensions d'analyse | Établissement, date |
| Fréquence | Quotidienne |
| Sources | commandes |
| Filtres | Aucun |
| Valeur de contrôle | 3,04 % |
| Modèles dbt | – |
| Écrans de l'application | – |
| Pages Power BI | Etablissement · TB-5 · Activité |
| Mesures Power BI | K15 Taux d, K15 Taux d, K15 Taux d |
| Modules ML | – |

Valeurs attendues de la recette Power BI (table `Recette`) :

| Ligne | Mesure | Filtre | Attendu |
|---|---|---|---|
| R23 | K15 Taux d'annulation | 2024-2026 | 0.0303738 |
| R54 | K15 Taux d'annulation A-1 | 2026 | 0.0309353 |

## K16

**Chiffre d'affaires facturé et encaissé** · Facturation · besoin BM-13 · propriétaire Finance

| | |
|---|---|
| Définition | Montants facturés par MenuScan et paiements reçus |
| Formule | SUM(montant_net_ht) des factures ; SUM(montant_ttc) des paiements réussis |
| Unité | DT HT, DT TTC |
| Grain | Facture / paiement |
| Règle de période | Mois de facturation ; encaissé au mois du paiement |
| Dimensions d'analyse | Mois, type de facture, mode de paiement |
| Fréquence | Quotidienne |
| Sources | factures, paiements |
| Filtres | Paiements au statut reussi |
| Valeur de contrôle | 103 760 DT HT facturés en 2026 |
| Modèles dbt | – |
| Écrans de l'application | – |
| Pages Power BI | Startup · TB-1 · Croissance |
| Mesures Power BI | K16 Facturé HT, K16 Encaissé TTC, K16 Facturé HT A-1, K16 Facturé HT évolution A-1, K16 Encaissé TTC A-1, K16 Encaissé TTC évolution A-1 |
| Modules ML | – |

Valeurs attendues de la recette Power BI (table `Recette`) :

| Ligne | Mesure | Filtre | Attendu |
|---|---|---|---|
| R26 | K16 Facturé (DT HT) | 2026 | 103760 |
| R27 | K16 Encaissé (DT TTC) | 2026 | 122439.1 |
| R55 | K16 Facturé A-1 (DT HT) | 2026 | 64610 |

## K17

**Retards et impayés** · Facturation · besoin BM-13 · propriétaire Finance

| | |
|---|---|
| Définition | Factures payées après l'échéance ; factures impayées |
| Formule | COUNT(payee_en_retard) / COUNT(factures à payer) ; COUNT(impayee) |
| Unité | %, nombre |
| Grain | Facture |
| Règle de période | Factures émises sur la période ; retard mesuré à la date d'arrêté |
| Dimensions d'analyse | Mois, mode de paiement |
| Fréquence | Hebdomadaire |
| Sources | factures |
| Filtres | Factures de montant TTC positif |
| Valeur de contrôle | 9,9 % en retard ; 25 impayées (2026) |
| Modèles dbt | app_vue360_etablissement |
| Écrans de l'application | Vue 360 établissement |
| Pages Power BI | Startup · TB-1 · Croissance |
| Mesures Power BI | K17 Taux de factures payées en retard, K17 Factures impayées, K17 Taux de factures payées en retard A-1, K17 Taux de factures payées en retard écart A-1 |
| Modules ML | – |

Valeurs attendues de la recette Power BI (table `Recette`) :

| Ligne | Mesure | Filtre | Attendu |
|---|---|---|---|
| R28 | K17 Factures payées en retard | 2026 | 0.098723 |
| R29 | K17 Factures impayées | 2026 | 25 |

## K18

**Délai de résolution et satisfaction** · Support · besoin BM-11 · propriétaire Succès client

| | |
|---|---|
| Définition | Délai médian des tickets résolus ; note moyenne des gérants |
| Formule | MEDIAN(delai_resolution_heures) ; AVG(note_satisfaction) |
| Unité | Heures, /5 |
| Grain | Ticket |
| Règle de période | Tickets résolus sur la période ; médiane en heures |
| Dimensions d'analyse | Catégorie, mois |
| Fréquence | Hebdomadaire |
| Sources | tickets_support |
| Filtres | Tickets résolus |
| Valeur de contrôle | 5,6 h ; 3,9 / 5 |
| Modèles dbt | app_vue360_etablissement, fait_ticket_support |
| Écrans de l'application | Vue 360 établissement |
| Pages Power BI | Startup · TB-4 · Pilotage ML |
| Mesures Power BI | K18 Délai de résolution médian (h), K18 Satisfaction moyenne, K18 Délai de résolution médian (h) A-1, K18 Délai de résolution médian (h) écart A-1, K18 Satisfaction moyenne A-1, K18 Satisfaction moyenne écart A-1 |
| Modules ML | – |

Valeurs attendues de la recette Power BI (table `Recette`) :

| Ligne | Mesure | Filtre | Attendu |
|---|---|---|---|
| R30 | K18 Délai de résolution médian (h) | 2024-2026 | 5.6 |
| R31 | K18 Satisfaction moyenne | 2024-2026 | 3.923913 |

## K19

**Score de risque de résiliation** · Rétention · besoin BM-08 · propriétaire Succès client

| | |
|---|---|
| Définition | Probabilité qu'un établissement actif résilie le mois suivant |
| Formule | Sortie du modèle de ML (phase 7) |
| Unité | 0 à 1 |
| Grain | Établissement × mois |
| Règle de période | Score du mois suivant, calculé à la fin du dernier mois complet |
| Dimensions d'analyse | Établissement, mois |
| Fréquence | Mensuelle |
| Sources | Schéma ml (phase 7) |
| Filtres | Établissements actifs |
| Valeur de contrôle | Phase 7 |
| Modèles dbt | – |
| Écrans de l'application | Pilotage ML, Vue 360 établissement, Établissements à risque |
| Pages Power BI | Startup · TB-4 · Pilotage ML |
| Mesures Power BI | – |
| Modules ML | 08_analyse_ml/00_commun/menuscan_analytics/modeles.py, 08_analyse_ml/03_machine_learning/scorer_resiliation.py |

Valeurs attendues de la recette Power BI (table `Recette`) :

| Ligne | Mesure | Filtre | Attendu |
|---|---|---|---|
| R42 | K19 Établissements scorés | 31/12/2026 | 265 |
| R43 | K19 Établissements en alerte | 31/12/2026 | 27 |
| R44 | K19 MRR menacé (DT HT) | 31/12/2026 | 850 |
| R45 | K19 Probabilité moyenne | 31/12/2026 | 0.037358 |

## K20

**Entonnoir en salle détaillé** · Usage · besoin BM-12 · propriétaire Produit et technique

| | |
|---|---|
| Définition | Part des sessions qui atteignent chaque étape : article consulté, panier, commande |
| Formule | COUNT(a_vu_article) ; COUNT(a_ajoute_panier) ; COUNT(a_commande), chacun / COUNT(session_id) |
| Unité | % |
| Grain | Session |
| Règle de période | Comme K13. Application : 30 jours glissants jusqu'à la veille ou Ramadan |
| Dimensions d'analyse | Formule, type, langue, appareil, heure |
| Fréquence | Quotidienne |
| Sources | sessions, evenements |
| Filtres | Formules Commande et Pro pour le panier et la commande |
| Valeur de contrôle | Commande : 86,6 % ; 68,0 % ; 60,0 %. Pro : 86,1 % ; 74,6 % ; 66,5 % |
| Modèles dbt | app_tableau_bord, fait_session |
| Écrans de l'application | Tableau de bord (gérant) |
| Pages Power BI | Etablissement · TB-6 · Menu |
| Mesures Power BI | K20 Étape 1 Article consulté, K20 Étape 2 Panier, K20 Étape 3 Commande |
| Modules ML | – |

Valeurs attendues de la recette Power BI (table `Recette`) :

| Ligne | Mesure | Filtre | Attendu |
|---|---|---|---|
| R32 | K20 Étape 1 Article consulté | formule Commande | 0.8664309 |
| R33 | K20 Étape 2 Panier | formule Commande | 0.6797388 |

## K21

**Marge brute estimée et taux de coût** · Activité en salle · besoin BM-17 · propriétaire Gérants

| | |
|---|---|
| Définition | Ventes servies moins le coût des matières estimé avec le taux de coût de la catégorie (hypothèses documentées, D-28) |
| Formule | SUM(montant_ligne_ttc × (1 - taux_cout)) ; SUM(montant_ligne_ttc × taux_cout) / SUM(montant_ligne_ttc) |
| Unité | DT TTC, % |
| Grain | Ligne de commande servie |
| Règle de période | Période filtrée. Application : N derniers jours jusqu'à la veille (var ingenierie_jours) |
| Dimensions d'analyse | Établissement, catégorie, article, mois |
| Fréquence | Quotidienne |
| Sources | lignes_commande, articles, categories_menu, seed taux_cout_categorie |
| Filtres | Commandes servies |
| Valeur de contrôle | 2026 : marge 1 093 756 DT ; taux de coût 25,3 % |
| Modèles dbt | app_ingenierie_menu |
| Écrans de l'application | – |
| Pages Power BI | Etablissement · TB-6 · Menu |
| Mesures Power BI | K21 Marge brute estimée TTC, K21 Taux de coût estimé, K21 Marge brute estimée TTC A-1, K21 Marge brute estimée TTC évolution A-1, K21 Taux de coût estimé A-1, K21 Taux de coût estimé écart A-1 |
| Modules ML | – |

Valeurs attendues de la recette Power BI (table `Recette`) :

| Ligne | Mesure | Filtre | Attendu |
|---|---|---|---|
| R34 | K21 Marge brute estimée (DT TTC) | 2026 | 1093756.116 |
| R35 | K21 Taux de coût estimé | 2026 | 0.2533099 |

## K22

**Classement des plats (ingénierie de menu)** · Activité en salle · besoin BM-17 · propriétaire Gérants

| | |
|---|---|
| Définition | Classe de chaque plat d'un établissement selon sa popularité et sa marge unitaire : vedette, cheval de labour, énigme, poids mort (Kasavana et Smith, 1982) |
| Formule | Populaire si part des quantités ≥ 70 % × 1 / N plats vendus ; rentable si marge unitaire ≥ marge moyenne pondérée de l'établissement |
| Unité | Classe |
| Grain | Établissement × plat |
| Règle de période | N derniers jours jusqu'à la veille (var ingenierie_jours) ; historique : 6 derniers mois (var ingenierie_historique_mois) |
| Dimensions d'analyse | Établissement, article, période |
| Fréquence | Mensuelle |
| Sources | lignes_commande, articles, seed taux_cout_categorie |
| Filtres | Commandes servies ; une analyse par établissement |
| Valeur de contrôle | 2026 : vedettes 23,0 % ; chevaux de labour 31,7 % ; énigmes 21,4 % ; poids morts 23,9 % des 4 694 couples établissement-plat |
| Modèles dbt | app_ingenierie_menu, app_ingenierie_menu_historique |
| Écrans de l'application | Ingénierie de menu |
| Pages Power BI | Etablissement · TB-6 · Menu |
| Mesures Power BI | K22 Marge unitaire estimée, K22 Classe du plat, K22 Classe (calcul), K22 Nombre de vedettes, K22 Nombre de chevaux de labour, K22 Nombre d, K22 Nombre de poids morts |
| Modules ML | – |

Valeurs attendues de la recette Power BI (table `Recette`) :

| Ligne | Mesure | Filtre | Attendu |
|---|---|---|---|
| R36 | K22 Nombre de vedettes | 2026 | 1078 |
| R37 | K22 Nombre de chevaux de labour | 2026 | 1487 |
| R38 | K22 Nombre d'énigmes | 2026 | 1006 |
| R39 | K22 Nombre de poids morts | 2026 | 1123 |

## K23

**Effet du Ramadan** · Activité en salle · besoin BM-18 · propriétaire Gérants

| | |
|---|---|
| Définition | Écart de comportement entre les jours de Ramadan et les autres jours ; validation d'un effet injecté par le générateur, pas une découverte (A-18) |
| Formule | Part des commandes servies après 19 h, Ramadan et hors Ramadan ; commandes par jour |
| Unité | %, nombre |
| Grain | Commande servie × type de jour |
| Règle de période | Jours de Ramadan contre autres jours ; soir = de 19 h à 2 h. Application : dernier Ramadan contre le précédent (C3) |
| Dimensions d'analyse | Période d'activité, heure, année |
| Fréquence | Annuelle |
| Sources | commandes, dim_calendrier |
| Filtres | Commandes servies |
| Valeur de contrôle | Après 19 h : 91,8 % en Ramadan ; 33,3 % hors Ramadan |
| Modèles dbt | app_suggestion_carte, app_tableau_bord_saisons |
| Écrans de l'application | Menu (gérant), Tableau de bord (gérant) |
| Pages Power BI | Etablissement · TB-7 · Temps |
| Mesures Power BI | K23 Part du soir en Ramadan, K23 Part du soir hors Ramadan, K23 Commandes par jour en Ramadan, K23 Commandes par jour hors Ramadan |
| Modules ML | – |

Valeurs attendues de la recette Power BI (table `Recette`) :

| Ligne | Mesure | Filtre | Attendu |
|---|---|---|---|
| R40 | K23 Part du soir en Ramadan | 2024-2026 | 0.9177434 |
| R41 | K23 Part du soir hors Ramadan | 2024-2026 | 0.3331768 |

## K24

**Précision du score de risque (AUC glissante)** · Rétention · besoin BM-08 · propriétaire Succès client

| | |
|---|---|
| Définition | Capacité du score K19 à classer avant les autres les établissements qui résilient, mesurée après coup sur les mois écoulés |
| Formule | AUC par les rangs (Mann-Whitney) sur les 3 derniers mois observés ; intervalle à 95 % par bootstrap ; statut Conforme si ≥ 0,75 |
| Unité | 0 à 1 |
| Grain | Mois observé |
| Règle de période | Fenêtre glissante de 3 mois (FENETRE_AUC) ; seuil 0,75 (SEUIL_AUC) |
| Dimensions d'analyse | Mois observé |
| Fréquence | Mensuelle |
| Sources | Schéma ml (suivi_derive) |
| Filtres | Établissements scorés dont le mois suivant est connu |
| Valeur de contrôle | 0,780 à fin 11/2026 (minimum 0,763) : Conforme |
| Modèles dbt | – |
| Écrans de l'application | Pilotage ML |
| Pages Power BI | – |
| Mesures Power BI | – |
| Modules ML | 08_analyse_ml/00_commun/menuscan_analytics/modeles.py |

## K25

**Dérive des variables du score (PSI)** · Rétention · besoin BM-08 · propriétaire Succès client

| | |
|---|---|
| Définition | Écart entre la distribution de chaque variable du modèle au mois observé et celle de l'apprentissage |
| Formule | PSI = Σ (p_obs − p_ref) × ln(p_obs / p_ref) sur 10 classes de la référence |
| Unité | Indice |
| Grain | Variable × mois observé |
| Règle de période | Dernier mois observé contre l'échantillon d'apprentissage ; seuils 0,10 et 0,25 |
| Dimensions d'analyse | Variable, mois observé |
| Fréquence | Mensuelle |
| Sources | Schéma ml (derive_variables) |
| Filtres | Variables du modèle publié |
| Valeur de contrôle | anciennete_mois 0,563 ; log_tendance_usage 0,400 (dérive forte) |
| Modèles dbt | – |
| Écrans de l'application | Pilotage ML |
| Pages Power BI | – |
| Mesures Power BI | – |
| Modules ML | 08_analyse_ml/00_commun/menuscan_analytics/modeles.py |

## K26

**Effet des appels sur la résiliation (groupe témoin)** · Rétention · besoin BM-08 · propriétaire Succès client

| | |
|---|---|
| Définition | Écart de résiliation le mois suivant entre les alertes non appelées (20 % tirées au hasard) et les alertes contactées |
| Formule | Taux témoins − taux contactées ; intervalle à 95 % par bootstrap par établissement |
| Unité | Points de % |
| Grain | Alerte (établissement × mois) |
| Règle de période | Alertes de 12/2025 à 11/2026 ; résiliation le mois suivant l'alerte |
| Dimensions d'analyse | Mois de l'alerte |
| Fréquence | Mensuelle |
| Sources | Schéma ml (groupe_temoin, mesure_temoin) |
| Filtres | Alertes K19 ; tirage « menuscan-a4\|etab\|mois » (PO-13) |
| Valeur de contrôle | Contactées 14,9 % ; témoins 14,0 % ; écart −0,9 point [−11,0 ; +10,7] (campagne simulée) |
| Modèles dbt | – |
| Écrans de l'application | Pilotage ML |
| Pages Power BI | – |
| Mesures Power BI | – |
| Modules ML | 08_analyse_ml/00_commun/menuscan_analytics/modeles.py |

## K27

**Taux de prise des suggestions « Souvent pris avec » (test A/B)** · Activité en salle · besoin BM-16 · propriétaire Produit et technique

| | |
|---|---|
| Définition | Part des commandes contenant un plat à suggestions qui contiennent aussi un plat suggéré, groupe B (voit les suggestions) contre groupe A |
| Formule | COUNT(commandes avec un plat suggéré) / COUNT(commandes avec un plat à suggestions), par groupe ; écart B − A et intervalle à 95 % par bootstrap par table |
| Unité | % |
| Grain | Commande |
| Règle de période | Commandes de 2026 |
| Dimensions d'analyse | Groupe A/B |
| Fréquence | Mensuelle |
| Sources | Schéma ml (mesure_ab), lignes_commande, recommandations |
| Filtres | Tables des établissements Pro ; tirage « menuscan-b5\|table » (B5) |
| Valeur de contrôle | Calcul du 15/12/2026 : A 17,8 % ; B 16,3 % ; écart −1,5 point [−3,4 ; +0,2] (campagne simulée). L'intervalle varie avec les commandes de l'application copiées dans l'entrepôt |
| Modèles dbt | – |
| Écrans de l'application | Pilotage ML |
| Pages Power BI | – |
| Mesures Power BI | – |
| Modules ML | 08_analyse_ml/00_commun/menuscan_analytics/modeles.py |

## K28

**Erreur de la prévision d'affluence** · Activité en salle · besoin BM-14 · propriétaire Gérants

| | |
|---|---|
| Définition | Écart moyen entre les commandes prévues et servies par jour, comparé à la prévision naïve « comme la semaine dernière » |
| Formule | AVG(\|prévu − réel\|) par jour sur les 28 derniers jours ; prévision = moyenne des mêmes jour et heure sur 8 semaines, Ramadan exclu |
| Unité | Commandes par jour |
| Grain | Établissement × jour |
| Règle de période | 28 derniers jours jusqu'à la veille (var prevision_eval_jours) ; historique 8 semaines (var prevision_semaines) |
| Dimensions d'analyse | Établissement |
| Fréquence | Quotidienne |
| Sources | commandes (app_prevision_evaluation) |
| Filtres | Commandes servies |
| Valeur de contrôle | Calcul du 15/12/2026 (évaluation du 17/11 au 14/12) : ETB0019 1,1 contre 1,6 pour la naïve ; 124 établissements sur 167 font mieux que la naïve. Ce nombre varie avec la date du calcul : de 68 à 83 % des établissements sur les 59 calculs du 01/11 au 29/12/2026 (médiane 79 %), voir 09_recette/07-Tableaux de bord/k28_stabilite.csv. À citer en fourchette |
| Modèles dbt | app_prevision_evaluation |
| Écrans de l'application | Tableau de bord (gérant) |
| Pages Power BI | – |
| Mesures Power BI | – |
| Modules ML | – |
