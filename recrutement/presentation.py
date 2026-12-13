"""Transforme les messages structurés des agents en phrases françaises."""

from .evaluation import AGENTS

ORDRE_PHASES = {"demande": 0, "evaluation": 1, "tour": 2, "proposition": 3, "arguments": 4,
                "position": 5, "consensus": 6, "cloture": 7, "bulletin": 8}


def nom_agent(agent: str) -> str:
    return AGENTS.get(agent, "Agent Coordinateur")


def journal_ordonne(journal: list) -> list:
    """Les messages asynchrones sont rangés par tour puis par phase."""
    return sorted(journal, key=lambda m: (m["tour"], ORDRE_PHASES[m["type"]], m["auteur"]))


def phrase(m: dict, noms: dict) -> str:
    type_ = m["type"]
    if type_ == "demande":
        return "Merci d'évaluer les candidats, chacun dans son domaine et sans vous concerter."
    if type_ == "evaluation":
        notes = sorted(m["notes"].items(), key=lambda x: -x[1]["note"])
        return "Voici mes notes : " + ", ".join(f"{noms[c]} {n['note']:g}" for c, n in notes) + "."
    if type_ == "tour":
        return "Fin de la négociation : publiez vos dernières réserves puis votez." if m["cloture"] \
            else f"J'ouvre le tour {m['tour']} : faites vos propositions."
    if type_ == "proposition":
        return f"Je propose **{noms[m['candidat']]}** (mon opinion : {m['opinion']:g}/100)."
    if type_ in ("arguments", "cloture"):
        textes = [f"{noms[c]} : {r['texte']} (réserve {r['gravite']})"
                  for c, liste in m["reserves"].items() for r in liste]
        return "Mes réserves : " + " ; ".join(textes) + "." if textes else "Je n'ai pas de réserve à ajouter."
    if type_ == "position":
        oui = [noms[c] for c, ok in m["avis"].items() if ok]
        non = [noms[c] for c, ok in m["avis"].items() if not ok]
        parties = []
        if oui:
            parties.append("J'accepte " + ", ".join(oui))
        if non:
            parties.append("je refuse " + ", ".join(non))
        texte = " ; ".join(parties)
        texte = texte[0].upper() + texte[1:] + "."
        if not m["avis"].get(m["preference"], False):
            texte += f" Contre-proposition : {noms[m['preference']]}."
        return texte
    if type_ == "consensus":
        return f"Accord unanime sur **{noms[m['candidat']]}**."
    opinions = sorted(m["opinions"].items(), key=lambda x: -x[1])
    return "Mon bulletin : " + " > ".join(f"{noms[c]} ({v:g})" for c, v in opinions) + "."


def arguments_entendus(journal: list) -> list:
    """Liste sans doublon des réserves publiées : (candidat, agent, texte, gravité)."""
    vus = {}
    for m in journal_ordonne(journal):
        if m["type"] in ("arguments", "cloture"):
            for c, liste in m["reserves"].items():
                for r in liste:
                    vus.setdefault((c, m["auteur"], r["texte"]), r["gravite"])
    return [(*cle, gravite) for cle, gravite in vus.items()]
