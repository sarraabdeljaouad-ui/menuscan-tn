# Audit d'accessibilité de l'application (vérification 4, 30/12/2026)

## Objet

La grille d'évaluation (critère « Qualité d'usage ») relevait l'absence de test d'accessibilité. Cet audit contrôle les écrans de l'application avec un outil reconnu, corrige ce qui dépend du projet et note ce qui n'en dépend pas.

## Méthode

- Outil : **axe-core 4** (Deque), règles **WCAG 2.1 niveaux A et AA**, lancé dans Chromium par `outils/audit_accessibilite.py`.
- Base : démonstration (`menuscan_demo`), applications lancées en local (client sur le port 8501, équipe sur 8502).
- **15 écrans** : menu client en français et en arabe (largeur de téléphone, 390 px), connexion de l'équipe, les 7 écrans du gérant (formule Pro), les 2 écrans du serveur, les 3 écrans du succès client (largeur 1 440 px).
- Résultats bruts : `accessibilite_avant.json` et `accessibilite_apres.json`.

## Résultats

| Règle | Gravité | Avant | Après | Cause |
|---|---|---|---|---|
| `image-alt` : image sans texte de remplacement | critique | 26 éléments, 1 écran | **0** | QR codes des tables affichés avec `st.image`, qui ne permet pas de texte de remplacement |
| `color-contrast` : contraste insuffisant | grave | 3 éléments, 3 écrans | **0** | gris `#64748B` sur le fond `#F3F6FC` (4,39 pour 4,5 exigé) ; lien dans une légende rendue à 60 % d'opacité (2,8) |
| `list` et `listitem` : structure de liste | grave | 68 éléments, 10 écrans | 68 | menu latéral généré par Streamlit 1.69 (`stSidebarNav`) : hors du code du projet |

## Corrections

1. **QR codes** (`equipe/vues/qr_codes.py`) : image insérée en HTML avec un texte de remplacement, par exemple « QR code de la table T12, ouvre le menu de cette table ».
2. **Gris secondaire** (`client/app.py`, `equipe/vues/tableau.py`) : `#64748B` remplacé par `#475569`, le gris déjà utilisé par le thème (contraste 7,0).
3. **Légendes** (`commun/theme.py`) : opacité ramenée à 1 et texte en `#475569` ; liens des légendes en bleu souligné (contraste 6,4).

## Ce qui reste

- **Menu latéral de Streamlit** : des `<li>` sont placés dans des `<div>`. Un lecteur d'écran annonce mal le nombre d'entrées, mais les liens restent lisibles et utilisables au clavier. La correction relève de Streamlit, pas du projet ; à revoir à chaque mise à jour de Streamlit.
- **Non couvert par l'outil** : un outil automatique trouve environ un tiers des problèmes d'accessibilité. Ni test au lecteur d'écran (NVDA, TalkBack), ni parcours complet au clavier, ni test avec des personnes en situation de handicap n'ont été faits.
- **Test utilisateur** : il reste à faire avec de vrais gérants et serveurs (voir le protocole dans le guide de la vérification 4).

## Conclusion

0 défaut WCAG 2.1 A ou AA dans le code du projet sur les 15 écrans contrôlés (29 avant correction). Le seul défaut restant vient du cadre Streamlit.
