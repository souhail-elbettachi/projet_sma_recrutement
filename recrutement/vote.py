"""Algorithmes de décision collective.

Entrées : bulletins = {agent: {candidat: opinion}} et poids = {agent: poids}.
Chaque méthode renvoie {candidat: score} ; le plus grand score est le meilleur.
"""

import math
from itertools import combinations


def vote_pondere(bulletins: dict, poids: dict) -> dict:
    """Moyenne des opinions pondérée par les priorités du recruteur."""
    total = sum(poids[a] for a in bulletins)
    candidats = next(iter(bulletins.values()))
    return {c: round(sum(poids[a] * b[c] for a, b in bulletins.items()) / total, 2) for c in candidats}


def borda(bulletins: dict, poids: dict | None = None) -> dict:
    """Méthode de Borda : un agent, une voix. Les ex æquo se partagent les points."""
    scores = {c: 0.0 for c in next(iter(bulletins.values()))}
    for bulletin in bulletins.values():
        for c, valeur in bulletin.items():
            moins_bons = sum(v < valeur for v in bulletin.values())
            egaux = sum(v == valeur for v in bulletin.values()) - 1
            scores[c] += moins_bons + egaux / 2
    return scores


def copeland(bulletins: dict, poids: dict | None = None) -> dict:
    """Duels deux à deux : 1 point par duel gagné, 0,5 par duel nul."""
    scores = {c: 0.0 for c in next(iter(bulletins.values()))}
    for x, y in combinations(scores, 2):
        pour_x = sum(b[x] > b[y] for b in bulletins.values())
        pour_y = sum(b[y] > b[x] for b in bulletins.values())
        if pour_x > pour_y:
            scores[x] += 1
        elif pour_y > pour_x:
            scores[y] += 1
        else:
            scores[x] += 0.5
            scores[y] += 0.5
    return scores


METHODES = {
    "pondere": ("Vote pondéré", vote_pondere),
    "borda": ("Méthode de Borda", borda),
    "copeland": ("Méthode de Copeland", copeland),
}


def classer(methode: str, bulletins: dict, poids: dict, inadmissibles=(), consensus=None) -> list:
    """Classement final : [(candidat, score)].

    Ordre de priorité : candidats admissibles, candidat du consensus, score de la
    méthode, puis (départage) score pondéré et identifiant.
    """
    scores = METHODES[methode][1](bulletins, poids)
    departage = vote_pondere(bulletins, poids)
    ordre = sorted(scores, key=lambda c: (c in inadmissibles, c != consensus, -scores[c], -departage[c], c))
    return [(c, scores[c]) for c in ordre]


def ecarts_pour_gagner(bulletins: dict, poids: dict, candidat: str, inadmissibles=()) -> dict:
    """Ce qu'il faudrait à `candidat` pour passer en tête du vote pondéré.

    Pour chaque agent : nombre de points à ajouter à la note de ce seul agent (les autres
    inchangées) pour que le candidat dépasse tous ses rivaux admissibles. 0 s'il est déjà
    en tête ; None si même une note de 100 ne suffirait pas. Le consensus et
    l'admissibilité du candidat lui-même ne sont pas pris en compte ici.
    """
    total = sum(poids[a] for a in bulletins)

    def score(c):
        return sum(poids[a] * b[c] for a, b in bulletins.items()) / total

    rivaux = [score(c) for c in next(iter(bulletins.values())) if c != candidat and c not in inadmissibles]
    manque = max(rivaux, default=-math.inf) - score(candidat)
    ecarts = {}
    for agent, bulletin in bulletins.items():
        if manque < 0:
            ecarts[agent] = 0.0
            continue
        # strictement devant : on arrondit au dixième supérieur
        points = math.floor(manque * total / poids[agent] * 10 + 1e-9) / 10 + 0.1
        ecarts[agent] = round(points, 1) if bulletin[candidat] + points <= 100 else None
    return ecarts
