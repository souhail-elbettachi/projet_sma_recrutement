"""Agents SPADE et protocole de négociation.

Déroulement d'une session (performatives inspirées de FIPA-ACL) :
  1. request          Le coordinateur demande une évaluation indépendante.
  2. inform           Chaque agent diffuse ses notes aux autres.
  3. Tours (3 au maximum) :
       cfp            Le coordinateur ouvre le tour.
       propose        Chaque agent propose un candidat (son préféré au tour 1,
                      puis le meilleur compromis parmi ceux qu'il accepte).
       inform         Chaque agent annonce ses réserves sur les candidats proposés.
       accept/reject  Chaque agent se positionne sur chaque candidat proposé.
  4. inform           Les réserves restantes sont publiées, puis chacun vote avec la
                      note de son domaine (les arguments ont servi à négocier, pas à voter).

Les évaluateurs communiquent directement entre eux ; le coordinateur anime le
protocole et dépouille le vote, sans donner d'avis ni lire les profils.
"""

import asyncio
import json

from spade.agent import Agent
from spade.behaviour import CyclicBehaviour, OneShotBehaviour
from spade.message import Message

from . import base
from .evaluation import AGENTS, EVALUATEURS
from .negociation import Raisonnement

DOMAINE = "localhost"
MOT_DE_PASSE = "secret"
TOURS_MAX = 3
DELAI = 15  # secondes d'attente maximale d'un message


def adresse(nom: str) -> str:
    return f"{nom}@{DOMAINE}"


async def envoyer(comportement, destinataires, performative: str, contenu: dict) -> None:
    for destinataire in destinataires:
        message = Message(to=adresse(destinataire))
        message.set_metadata("performative", performative)
        message.body = json.dumps(contenu)
        await comportement.send(message)


class Courrier:
    """Boîte de réception : range les messages en attendant qu'ils soient utiles."""

    def __init__(self, comportement):
        self.comportement = comportement
        self.attente = []

    async def recevoir(self, type_: str, tour: int, nombre: int) -> list:
        """Attend `nombre` messages d'un type et d'un tour donnés."""
        trouves = []
        while True:
            for m in list(self.attente):
                if m["type"] == type_ and m["tour"] == tour and len(trouves) < nombre:
                    trouves.append(m)
                    self.attente.remove(m)
            if len(trouves) == nombre:
                return sorted(trouves, key=lambda m: m["auteur"])
            message = await self.comportement.receive(timeout=DELAI)
            if message is None:
                raise TimeoutError(f"message « {type_} » (tour {tour}) non reçu")
            self.attente.append(json.loads(message.body))


class AgentEvaluateur(Agent):
    """Agent autonome : lit son domaine, se forge une opinion, négocie et vote."""

    def __init__(self, nom: str, poste_id: int, ids: list | None = None, droit_veto: bool = True):
        super().__init__(adresse(nom), MOT_DE_PASSE)
        self.nom = nom
        self.poste_id = poste_id
        self.ids = ids  # candidats retenus (None = tous)
        self.droit_veto = droit_veto  # une réserve bloquante de ce domaine écarte-t-elle le candidat ?

    class Participer(CyclicBehaviour):
        async def on_start(self):
            self.courrier = Courrier(self)

        async def diffuser(self, performative, type_, tour, **contenu):
            pairs = [a for a in AGENTS if a != self.agent.nom] + ["coordinateur"]
            message = {"auteur": self.agent.nom, "type": type_, "tour": tour, "performative": performative, **contenu}
            await envoyer(self, pairs, performative, message)
            return message

        async def run(self):
            try:
                await self.negocier()
            except Exception as erreur:  # remonté au coordinateur
                await envoyer(self, ["coordinateur"], "failure",
                              {"auteur": self.agent.nom, "type": "erreur", "tour": 0, "texte": str(erreur)})
            self.kill()

        async def negocier(self):
            nom, nb_pairs = self.agent.nom, len(AGENTS) - 1

            # 1. Évaluation indépendante
            await self.courrier.recevoir("demande", 0, 1)
            poste, profils = base.vue_agent(self.agent.poste_id, nom, self.agent.ids)
            evaluations = {c: EVALUATEURS[nom](poste, p) for c, p in profils.items()}
            moi = Raisonnement(nom, evaluations, self.agent.droit_veto)

            # 2. Échange des notes (les réserves ne sont pas encore dévoilées)
            notes = {c: {"note": e["note"], "justification": e["justification"]} for c, e in evaluations.items()}
            await self.diffuser("inform", "evaluation", 0, notes=notes)
            for m in await self.courrier.recevoir("evaluation", 0, nb_pairs):
                moi.connaitre(m["auteur"], {c: n["note"] for c, n in m["notes"].items()})

            # 3. Tours de négociation
            tour = 1
            while True:
                ordre = (await self.courrier.recevoir("tour", tour, 1))[0]
                if ordre["cloture"]:
                    break
                choix = moi.proposer(tour)
                proposition = await self.diffuser("propose", "proposition", tour, candidat=choix,
                                                  opinion=moi.opinion(choix))
                autres = await self.courrier.recevoir("proposition", tour, nb_pairs)
                proposes = sorted({m["candidat"] for m in autres} | {proposition["candidat"]})

                await self.argumenter(moi, "arguments", tour, proposes)

                acceptables = moi.acceptables(tour)
                avis = {c: c in acceptables for c in proposes}
                preference = moi.proposer(tour)
                reponse = await self.diffuser("accept-proposal" if all(avis.values()) else "reject-proposal",
                                              "position", tour, avis=avis, preference=preference,
                                              opinions={c: moi.opinion(c) for c in proposes})
                for r in await self.courrier.recevoir("position", tour, nb_pairs):
                    moi.connaitre(r["auteur"], r["opinions"])
                tour += 1

            # 4. Publication des réserves restantes, puis vote
            await self.argumenter(moi, "cloture", tour, list(evaluations))
            await envoyer(self, ["coordinateur"], "inform", {
                "auteur": nom, "type": "bulletin", "tour": tour, "performative": "inform",
                "opinions": {c: moi.opinion(c) for c in evaluations},
                "votes": {c: moi.vote(c) for c in evaluations},
                "veto": [c for c in evaluations if moi.veto(c)],
            })

        async def argumenter(self, moi, type_, tour, candidats):
            """Annonce ses réserves et intègre celles des autres."""
            miennes = {c: moi.evaluations[c]["reserves"] for c in candidats if moi.evaluations[c]["reserves"]}
            await self.diffuser("inform", type_, tour, reserves=miennes)
            for message in await self.courrier.recevoir(type_, tour, len(AGENTS) - 1):
                for candidat, reserves in message["reserves"].items():
                    for reserve in reserves:
                        moi.recevoir_argument(candidat, message["auteur"], reserve)

    async def setup(self):
        self.add_behaviour(self.Participer())


class AgentCoordinateur(Agent):
    """Anime le protocole, tient le journal et recueille les bulletins."""

    def __init__(self, suivi=None):
        super().__init__(adresse("coordinateur"), MOT_DE_PASSE)
        self.suivi = suivi  # fonction appelée à chaque étape (affichage en direct)
        self.journal = []
        self.resultat = None
        self.erreur = None

    class Animer(OneShotBehaviour):
        def signaler(self, etape, tour=0, **details):
            if self.agent.suivi:
                self.agent.suivi({"etape": etape, "tour": tour, **details})

        async def annoncer(self, performative, type_, tour, **contenu):
            message = {"auteur": "coordinateur", "type": type_, "tour": tour, "performative": performative, **contenu}
            self.agent.journal.append(message)
            await envoyer(self, AGENTS, performative, message)

        async def collecter(self, type_, tour):
            messages = await self.courrier.recevoir(type_, tour, len(AGENTS))
            self.agent.journal.extend(messages)
            return messages

        async def run(self):
            self.courrier = Courrier(self)
            try:
                await self.animer()
            except Exception as erreur:
                pannes = [m["texte"] for m in self.courrier.attente if m["type"] == "erreur"]
                self.agent.erreur = " ; ".join(pannes) or str(erreur)

        async def animer(self):
            await self.annoncer("request", "demande", 0)
            self.signaler("demande")
            evaluations = await self.collecter("evaluation", 0)
            self.signaler("evaluation", notes={m["auteur"]: {c: n["note"] for c, n in m["notes"].items()}
                                               for m in evaluations})

            consensus, tour = None, 1
            while tour <= TOURS_MAX and consensus is None:
                await self.annoncer("cfp", "tour", tour, cloture=False)
                propositions = await self.collecter("proposition", tour)
                self.signaler("propositions", tour, propositions={m["auteur"]: m["candidat"] for m in propositions})
                arguments = await self.collecter("arguments", tour)
                self.signaler("arguments", tour, reserves=sum(len(r) for m in arguments for r in m["reserves"].values()))
                positions = await self.collecter("position", tour)
                unanimes = [c for c in positions[0]["avis"] if all(p["avis"][c] for p in positions)]
                self.signaler("positions", tour, acceptations={c: sum(p["avis"][c] for p in positions)
                                                               for c in positions[0]["avis"]})
                if unanimes:
                    consensus = max(unanimes, key=lambda c: (sum(p["opinions"][c] for p in positions), c))
                    await self.annoncer("inform", "consensus", tour, candidat=consensus)
                    self.signaler("consensus", tour, candidat=consensus)
                else:
                    tour += 1

            dernier = tour if consensus else TOURS_MAX
            self.signaler("cloture", dernier + 1)
            await self.annoncer("cfp", "tour", dernier + 1, cloture=True)
            await self.collecter("cloture", dernier + 1)
            bulletins = await self.collecter("bulletin", dernier + 1)
            self.signaler("vote", dernier + 1)

            self.agent.resultat = {
                "initiales": {m["auteur"]: {c: n["note"] for c, n in m["notes"].items()} for m in evaluations},
                "justifications": {m["auteur"]: {c: n["justification"] for c, n in m["notes"].items()}
                                   for m in evaluations},
                "finales": {b["auteur"]: b["opinions"] for b in bulletins},  # après arguments (hors vote)
                "votes": {b["auteur"]: b["votes"] for b in bulletins},  # bulletins indépendants
                "inadmissibles": sorted({c for b in bulletins for c in b["veto"]}),
                "consensus": consensus,
                "tours": dernier,
                "journal": self.agent.journal,
            }

    async def setup(self):
        self.animation = self.Animer()
        self.add_behaviour(self.animation)


async def executer(poste_id: int, ids: list | None = None, veto: list | None = None, suivi=None) -> dict:
    """Démarre les cinq agents, attend la fin du protocole puis les arrête.

    `ids` : identifiants des candidats à comparer (tous les candidats du poste si absent).
    `veto` : agents dont une réserve bloquante écarte le candidat (tous si absent).
    `suivi` : fonction appelée à chaque étape du protocole (facultatif)."""
    veto = list(AGENTS) if veto is None else veto
    evaluateurs = [AgentEvaluateur(nom, poste_id, ids, nom in veto) for nom in AGENTS]
    coordinateur = AgentCoordinateur(suivi)
    try:
        for agent in evaluateurs:
            await agent.start()
        await coordinateur.start()
        await asyncio.wait_for(coordinateur.animation.join(), timeout=60)
    finally:
        for agent in [coordinateur, *evaluateurs]:
            await agent.stop()
    if coordinateur.resultat is None:
        raise RuntimeError(coordinateur.erreur or "la session n'a produit aucun résultat")
    return coordinateur.resultat
