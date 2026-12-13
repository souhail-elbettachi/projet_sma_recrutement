"""Raisonnement privé d'un agent évaluateur (indépendant de SPADE, donc testable)."""

from .evaluation import PENALITES

# Personnalité de chaque agent :
#   sensibilite : poids accordé aux arguments des autres (0 à 1)
#   concession  : points de tolérance gagnés à chaque nouveau tour
PROFILS = {
    "technique": {"sensibilite": 0.6, "concession": 6},
    "experience": {"sensibilite": 0.7, "concession": 8},
    "formation": {"sensibilite": 0.8, "concession": 11},
    "comportemental": {"sensibilite": 0.6, "concession": 8},
}


class Raisonnement:
    """Croyances d'un agent : ses propres évaluations et les arguments reçus."""

    def __init__(self, nom: str, evaluations: dict):
        self.nom = nom
        self.evaluations = evaluations  # {id_candidat: évaluation}
        self.sensibilite = PROFILS[nom]["sensibilite"]
        self.concession = PROFILS[nom]["concession"]
        self.arguments = {}  # {(id_candidat, agent, texte): gravité}

    def recevoir_argument(self, candidat: str, auteur: str, reserve: dict) -> None:
        # Ses propres réserves sont déjà prises en compte dans sa note ;
        # un même argument n'est compté qu'une seule fois.
        if auteur != self.nom:
            self.arguments[(candidat, auteur, reserve["texte"])] = reserve["gravite"]

    def opinion(self, candidat: str) -> float:
        """Note de l'agent, diminuée des arguments adverses qu'il a entendus."""
        malus = sum(PENALITES[g] for (c, _, _), g in self.arguments.items() if c == candidat)
        return round(max(0.0, self.evaluations[candidat]["note"] - self.sensibilite * malus), 1)

    def veto(self, candidat: str) -> bool:
        """Un agent n'accepte jamais un candidat bloquant dans son propre domaine."""
        return any(r["gravite"] == "bloquante" for r in self.evaluations[candidat]["reserves"])

    def classement(self) -> list:
        return sorted(self.evaluations, key=lambda c: (-self.opinion(c), c))

    def acceptables(self, tour: int) -> list:
        """Candidats dont l'opinion reste proche du préféré (concession monotone)."""
        possibles = [c for c in self.classement() if not self.veto(c)]
        if not possibles:
            return []
        seuil = self.opinion(possibles[0]) - self.concession * (tour - 1)
        return [c for c in possibles if self.opinion(c) >= seuil]

    def proposer(self, tour: int, soutiens: dict) -> str:
        """Parmi les candidats acceptables, propose le plus soutenu au tour précédent."""
        choix = self.acceptables(tour) or self.classement()
        return max(choix, key=lambda c: (soutiens.get(c, 0), self.opinion(c)))
