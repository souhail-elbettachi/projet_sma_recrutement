"""Raisonnement privé d'un agent évaluateur (indépendant de SPADE, donc testable).

Deux grandeurs distinctes :
  - l'opinion : la note de l'agent, révisée par les arguments entendus. Elle guide la
    négociation (propositions, acceptations, refus) ;
  - le vote : la note de son propre domaine, jamais révisée. Une réserve est déjà
    comptée par l'agent qui l'émet ; la recompter chez ceux qui l'entendent ferait
    peser plusieurs fois le même défaut dans le vote. Des votes indépendants sont
    aussi la condition du théorème du jury de Condorcet.
"""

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
    """Croyances d'un agent : ses évaluations, les arguments reçus et les avis connus des autres."""

    def __init__(self, nom: str, evaluations: dict, droit_veto: bool = True):
        self.nom = nom
        self.evaluations = evaluations  # {id_candidat: évaluation}
        self.droit_veto = droit_veto
        self.sensibilite = PROFILS[nom]["sensibilite"]
        self.concession = PROFILS[nom]["concession"]
        self.arguments = {}  # {(id_candidat, agent, texte): gravité}
        self.avis_pairs = {}  # {agent: {id_candidat: dernière opinion connue}}

    def recevoir_argument(self, candidat: str, auteur: str, reserve: dict) -> None:
        # Ses propres réserves sont déjà prises en compte dans sa note ;
        # un même argument n'est compté qu'une seule fois.
        if auteur != self.nom:
            self.arguments[(candidat, auteur, reserve["texte"])] = reserve["gravite"]

    def connaitre(self, auteur: str, opinions: dict) -> None:
        """Mémorise les notes ou opinions annoncées par un autre agent."""
        if auteur != self.nom:
            self.avis_pairs.setdefault(auteur, {}).update(opinions)

    def opinion(self, candidat: str) -> float:
        """Note de l'agent, diminuée des arguments adverses qu'il a entendus."""
        malus = sum(PENALITES[g] for (c, _, _), g in self.arguments.items() if c == candidat)
        return round(max(0.0, self.evaluations[candidat]["note"] - self.sensibilite * malus), 1)

    def vote(self, candidat: str) -> float:
        """Bulletin de l'agent : sa note de domaine, indépendante des arguments entendus."""
        return self.evaluations[candidat]["note"]

    def veto(self, candidat: str) -> bool:
        """Un agent qui a le droit de veto n'accepte jamais un candidat bloquant dans son domaine."""
        return self.droit_veto and any(r["gravite"] == "bloquante" for r in self.evaluations[candidat]["reserves"])

    def classement(self) -> list:
        return sorted(self.evaluations, key=lambda c: (-self.opinion(c), c))

    def acceptables(self, tour: int) -> list:
        """Candidats dont l'opinion reste proche du préféré (concession monotone)."""
        possibles = [c for c in self.classement() if not self.veto(c)]
        if not possibles:
            return []
        seuil = self.opinion(possibles[0]) - self.concession * (tour - 1)
        return [c for c in possibles if self.opinion(c) >= seuil]

    def compromis(self, candidat: str) -> float:
        """Satisfaction du moins satisfait : minimum des opinions connues (la sienne comprise)."""
        connues = [avis[candidat] for avis in self.avis_pairs.values() if candidat in avis]
        return min([self.opinion(candidat), *connues])

    def proposer(self, tour: int) -> str:
        """Tour 1 : son préféré. Ensuite : parmi ses candidats acceptables, celui qui
        satisfait le mieux l'agent le moins satisfait. Un candidat que personne n'a
        préféré peut ainsi émerger comme compromis."""
        choix = self.acceptables(tour) or self.classement()
        if tour == 1:
            return choix[0]
        return max(choix, key=lambda c: (self.compromis(c), self.opinion(c), c))
