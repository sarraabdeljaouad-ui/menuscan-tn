# -*- coding: utf-8 -*-
"""Recherche d'articles tolérante (nouvelles fonctions) : sans accents ni majuscules, et proche en cas de faute de frappe.

« crepe », « crèpe » ou « CREPE » trouvent « Crêpe Nutella » ; « pancaks » trouve « Pancakes ».
1. Correspondance exacte, une fois accents et majuscules retirés (nom ou description).
2. Sinon, articles dont un mot du nom ressemble à chaque mot cherché (ratio de similarité >= 0,75), les plus proches d'abord.
"""
import unicodedata
from difflib import SequenceMatcher

SEUIL = 0.75


def normaliser(texte):
    """Minuscules, sans accents, espaces simples : « Crêpe  Nutella » -> « crepe nutella »."""
    t = unicodedata.normalize("NFKD", str(texte or "")).encode("ascii", "ignore").decode("ascii") or str(texte or "")
    return " ".join(t.lower().replace("'", " ").replace("-", " ").split())


def _proche(mot, mots):
    """Meilleure similarité entre un mot cherché et les mots d'un nom (début de mot accepté : « croiss »)."""
    meilleur = 0.0
    for m in mots:
        if m.startswith(mot):
            return 1.0
        meilleur = max(meilleur, SequenceMatcher(None, mot, m).ratio(), SequenceMatcher(None, mot, m[:len(mot)]).ratio() - 0.05)
    return meilleur


def chercher(articles, texte):
    """Renvoie (articles trouvés, exact). exact = False si les résultats viennent de la recherche approchée."""
    q = normaliser(texte)
    if not q:
        return list(articles), True
    exacts = [a for a in articles if q in normaliser(a["nom_article"]) or q in normaliser(a.get("description"))]
    if exacts:
        return exacts, True
    notes = []
    for a in articles:
        mots = normaliser(a["nom_article"]).split()
        score = min(_proche(m, mots) for m in q.split())
        if score >= SEUIL:
            notes.append((score, a))
    notes.sort(key=lambda x: -x[0])
    return [a for _, a in notes], False
