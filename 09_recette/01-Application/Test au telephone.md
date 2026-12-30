# Test de bout en bout au téléphone (30/12/2026)

Démonstration en ligne (`menuscan-tn-client.streamlit.app` et `menuscan-tn-equipe.streamlit.app`), Café La Rotonde (formule Pro), table T3 (`TBL00317`). Un vrai téléphone a scanné le QR code affiché par l'écran « Tables et QR codes » du gérant ; l'équipe a suivi la commande sur un PC.

| Heure | Côté client (téléphone) | Côté équipe (PC) |
|---|---|---|
| 18:44 | QR code scanné, menu ouvert sur la table 3 | T3 passe à « Menu ouvert » |
| 18:46 | Panier : 1 cappuccino (peu sucré, bien chaud) et 1 pancakes, 22,100 DT ; commande envoyée, heure de service estimée | Commande CMD0097578 « En préparation », commandée par QR, 2 articles |
| 18:48 | Suivi : « Prête ! » | « À servir : Table 3, 2 articles prêts au passe » |
| 18:50 | Suivi : « Servie », « Bon appétit ! » | T3 « À encaisser · 22,100 DT » |
| 18:57 | Addition demandée par carte bancaire ; avis de 4 étoiles envoyé ; mode de paiement changé pour les espèces | Appel « Addition (carte bancaire) », puis « Addition (espèces) », espèces présélectionnées à l'encaissement |
| 18:58 | « Le serveur arrive, il apporte l'addition » | Addition préparée, puis encaissée et table libérée |
| 18:59 | « Merci, c'est réglé ! 22,100 DT réglés, en espèces » | T3 « Libre » |

**Résultat : conforme.** Toute la boucle fonctionne sur un vrai téléphone, sans le PC de développement : commande, préparation, service, avis, demande d'addition avec changement de mode de paiement, encaissement.

Preuves : `captures/telephone_parcours_client.jpg` (12 captures du téléphone) et `captures/telephone_parcours_equipe.jpg` (11 captures de l'équipe). La démonstration est remise à zéro chaque nuit : la commande n'existe plus dans la base, seules les captures font foi.
