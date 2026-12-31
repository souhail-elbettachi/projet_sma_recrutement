"""Expérience : la négociation change-t-elle la décision par rapport à un vote simple ?

    python experience.py [--sessions 2000] [--graine 2026] [--csv resultats.csv]

Chaque session tire un poste modèle et des candidats aléatoires. La négociation utilise le même
raisonnement que les agents (recrutement/negociation.py), sans SPADE pour aller vite ;
tests/test_experience.py vérifie que les vrais agents donnent le même résultat.

Le vote simple et la négociation excluent les mêmes candidats (veto) : l'écart mesuré vient donc
de la seule négociation. Les candidats sont fictifs : ces chiffres décrivent le comportement du
système, pas la qualité de vrais recrutements.
"""

import argparse
import csv
import random
from contextlib import contextmanager

from recrutement import demonstration, evaluation, negociation
from recrutement.evaluation import AGENTS, EVALUATEURS
from recrutement.negociation import Raisonnement
from recrutement.vote import METHODES, classer, vote_pondere

TOURS_MAX = 3  # comme recrutement/agents.py


def negocier(poste: dict, profils: dict) -> dict:
    """Rejoue le protocole des agents. profils = {identifiant: profil}."""
    evaluations = {a: {c: EVALUATEURS[a](poste, p) for c, p in profils.items()} for a in AGENTS}
    veto = poste.get("veto", list(AGENTS))
    agents = {a: Raisonnement(a, evaluations[a], a in veto) for a in AGENTS}
    votes = {a: {c: e["note"] for c, e in evaluations[a].items()} for a in AGENTS}
    for agent in agents.values():
        for a in AGENTS:
            agent.connaitre(a, votes[a])
    consensus, tour = None, 0
    while consensus is None and tour < TOURS_MAX:
        tour += 1
        proposes = sorted({agent.proposer(tour) for agent in agents.values()})
        for auteur in AGENTS:
            for c in proposes:
                for reserve in evaluations[auteur][c]["reserves"]:
                    for agent in agents.values():
                        agent.recevoir_argument(c, auteur, reserve)
        opinions = {a: {c: agents[a].opinion(c) for c in proposes} for a in AGENTS}
        unanimes = [c for c in proposes if all(c in agent.acceptables(tour) for agent in agents.values())]
        if unanimes:
            consensus = max(unanimes, key=lambda c: (sum(o[c] for o in opinions.values()), c))
        for agent in agents.values():
            for a in AGENTS:
                agent.connaitre(a, opinions[a])
    exclus = sorted(c for c in profils if any(agent.veto(c) for agent in agents.values()))
    return {"votes": votes, "consensus": consensus, "tours": tour, "inadmissibles": exclus}


@contextmanager
def reglages(penalites: float = 1, concessions: float = 1):
    """Multiplie provisoirement les pénalités et les concessions (analyse de sensibilité)."""
    p, profils = dict(evaluation.PENALITES), {a: dict(v) for a, v in negociation.PROFILS.items()}
    try:
        for g in p:
            evaluation.PENALITES[g] = p[g] * penalites
        for a in profils:
            negociation.PROFILS[a]["concession"] = profils[a]["concession"] * concessions
        yield
    finally:
        evaluation.PENALITES.update(p)
        for a in profils:
            negociation.PROFILS[a].update(profils[a])


def mesurer(sessions: int, candidats: int, graine: int) -> dict:
    rng = random.Random(graine)
    accords = exclus = 0
    change = dict.fromkeys(METHODES, 0)
    pertes, gains_minimum = [], []
    for _ in range(sessions):
        _, poste = rng.choice(demonstration.MODELES)
        profils = {f"C{i}": demonstration.candidat_aleatoire(poste, rng) for i in range(candidats)}
        r = negocier(poste, profils)
        exclus += len(r["inadmissibles"])
        c = r["consensus"]
        if c is None:
            continue
        accords += 1
        for m in METHODES:
            gagnant = classer(m, r["votes"], poste["poids"], r["inadmissibles"])[0][0]
            if gagnant != c:
                change[m] += 1
                if m == "pondere":
                    scores = vote_pondere(r["votes"], poste["poids"])
                    pertes.append(scores[gagnant] - scores[c])
                    gains_minimum.append(min(v[c] for v in r["votes"].values())
                                         - min(v[gagnant] for v in r["votes"].values()))

    def moyenne(x):
        return round(sum(x) / len(x), 1) if x else 0.0

    return {"candidats": candidats, "accord_%": round(100 * accords / sessions, 1),
            **{f"change_{m}_%": round(100 * n / sessions, 1) for m, n in change.items()},
            "perte_score_pondere": moyenne(pertes), "gain_note_la_plus_basse": moyenne(gains_minimum),
            "candidats_ecartes_%": round(100 * exclus / sessions / candidats, 1)}


def main() -> None:
    analyse = argparse.ArgumentParser(description="Négociation comparée au vote simple")
    analyse.add_argument("--sessions", type=int, default=2000)
    analyse.add_argument("--graine", type=int, default=2026)
    analyse.add_argument("--csv", help="fichier de sortie (facultatif)")
    options = analyse.parse_args()

    lignes = []
    for n in (4, 8, 15):
        lignes.append({"penalites": 1, "concessions": 1, **mesurer(options.sessions, n, options.graine)})
    for p, c in ((0.5, 1), (1.5, 1), (1, 0.5), (1, 1.5)):  # sensibilité, avec 8 candidats
        with reglages(p, c):
            lignes.append({"penalites": p, "concessions": c, **mesurer(options.sessions, 8, options.graine)})

    print(f"{options.sessions} sessions par ligne, graine {options.graine}\n")
    print("| " + " | ".join(lignes[0]) + " |\n|" + "---|" * len(lignes[0]))
    for ligne in lignes:
        print("| " + " | ".join(str(v) for v in ligne.values()) + " |")
    if options.csv:
        with open(options.csv, "w", newline="", encoding="utf-8") as f:
            ecrivain = csv.DictWriter(f, lignes[0], delimiter=";")
            ecrivain.writeheader()
            ecrivain.writerows(lignes)


if __name__ == "__main__":
    main()
