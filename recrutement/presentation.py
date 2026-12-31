"""Transforme les messages structurés des agents en phrases françaises, et prépare les exports."""

import csv
import io

from .evaluation import AGENTS, QUALITES, correspond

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
    votes = sorted(m.get("votes", m["opinions"]).items(), key=lambda x: -x[1])
    return "Mon bulletin (note de mon domaine) : " + " > ".join(f"{noms[c]} ({v:g})" for c, v in votes) + "."


def arguments_entendus(journal: list) -> list:
    """Liste sans doublon des réserves publiées : (candidat, agent, texte, gravité)."""
    vus = {}
    for m in journal_ordonne(journal):
        if m["type"] in ("arguments", "cloture"):
            for c, liste in m["reserves"].items():
                for r in liste:
                    vus.setdefault((c, m["auteur"], r["texte"]), r["gravite"])
    return [(*cle, gravite) for cle, gravite in vus.items()]


def export_csv(classement: list, noms: dict, inadmissibles, votes: dict, ponderes: dict) -> str:
    """Classement au format CSV (séparateur « ; », lisible par Excel en français)."""
    sortie = io.StringIO()
    ecrivain = csv.writer(sortie, delimiter=";")
    ecrivain.writerow(["Rang", "Candidat", "Score", "Statut", *(f"Vote {AGENTS[a]}" for a in AGENTS),
                       "Score pondéré"])
    for rang, (c, score) in enumerate(classement, 1):
        statut = "Critère obligatoire non satisfait" if c in inadmissibles else "Admissible"
        ecrivain.writerow([rang, noms[c], f"{score:g}", statut, *(f"{votes[a][c]:g}" for a in AGENTS),
                           f"{ponderes[c]:g}"])
    return sortie.getvalue()


GRAVITES = ("mineure", "majeure", "bloquante")  # de la plus faible à la plus forte


def resume_tours(journal: list) -> list:
    """Regroupe le journal par tour, pour un affichage synthétique.

    Chaque tour : {"tour", "cloture", "propositions": {agent: (candidat, opinion)},
    "reserves": {agent: [(candidat, texte, gravité)]}, "positions": {agent: message},
    "consensus": candidat ou None, "bulletins": {agent: message}}.
    """
    tours = {}
    for m in journal:
        if m["type"] in ("demande", "evaluation"):
            continue
        r = tours.setdefault(m["tour"], {"tour": m["tour"], "cloture": False, "propositions": {}, "reserves": {},
                                         "positions": {}, "consensus": None, "bulletins": {}})
        if m["type"] == "tour":
            r["cloture"] = m["cloture"]
        elif m["type"] == "proposition":
            r["propositions"][m["auteur"]] = (m["candidat"], m["opinion"])
        elif m["type"] in ("arguments", "cloture"):
            r["reserves"][m["auteur"]] = [(c, x["texte"], x["gravite"]) for c, liste in m["reserves"].items()
                                          for x in liste]
        elif m["type"] == "position":
            r["positions"][m["auteur"]] = m
        elif m["type"] == "consensus":
            r["consensus"] = m["candidat"]
        elif m["type"] == "bulletin":
            r["bulletins"][m["auteur"]] = m
    return [tours[t] for t in sorted(tours)]


def phrase_progres(e: dict, noms: dict) -> str:
    """Phrase affichée en direct pour une étape du protocole (voir lancer_session.py)."""
    etape, tour = e["etape"], e.get("tour", 0)
    if etape == "attente":
        return "Une autre session est en cours : celle-ci démarrera juste après."
    if etape == "demande":
        return "Le coordinateur demande à chaque agent une évaluation indépendante."
    if etape == "evaluation":
        preferes = {a: max(notes, key=notes.get) for a, notes in e["notes"].items()}
        return "Notes reçues. Préférés : " + ", ".join(f"{AGENTS[a]} → {noms.get(c, c)}"
                                                       for a, c in sorted(preferes.items())) + "."
    if etape == "propositions":
        return f"**Tour {tour}** · propositions : " + ", ".join(f"{AGENTS[a]} → {noms.get(c, c)}"
                                                              for a, c in sorted(e["propositions"].items())) + "."
    if etape == "arguments":
        return f"**Tour {tour}** · {e['reserves']} réserve(s) échangée(s)."
    if etape == "positions":
        return f"**Tour {tour}** · acceptations : " + ", ".join(
            f"{noms.get(c, c)} {n}/{len(AGENTS)}" for c, n in sorted(e["acceptations"].items(), key=lambda x: -x[1])) + "."
    if etape == "consensus":
        return f"**Accord unanime sur {noms.get(e['candidat'], e['candidat'])}** au tour {tour}."
    if etape == "cloture":
        return "Clôture : publication des dernières réserves, puis vote."
    if etape == "vote":
        return "Bulletins reçus : dépouillement."
    return etape


ATTENDU_ENTRETIEN = 4  # note d'entretien considérée comme « au niveau » (sur 5)


def axes_radar(poste: dict, profil: dict) -> list:
    """Axes du radar « profil face au poste » : [(libellé, % du niveau attendu ou None si inconnu)].

    100 % = exactement le niveau demandé par le poste (4/5 pour l'entretien) ; plafonné à 150 %.
    """

    def pourcentage(valeur, attendu):
        if valeur is None:
            return None
        return min(150.0, round(100 * valeur / attendu, 1)) if attendu else 100.0

    axes = [(f"{n}", pourcentage(profil["competences"].get(n), e["niveau"]))
            for n, e in poste["competences"].items()]
    axes.append(("Années d'expérience", pourcentage(profil.get("annees_experience"), poste["experience_min"])))
    themes = poste["themes_projets"]
    vus = [t for p in profil.get("projets", []) for t in p.get("themes", [])]
    couverts = sum(any(correspond(t, v) for v in vus) for t in themes)
    axes.append(("Thèmes de projets", pourcentage(couverts, len(themes))))
    axes.append(("Niveau d'études", pourcentage(profil.get("niveau_etudes"), poste["niveau_etudes"])))
    domaine = profil.get("domaine_etudes") or ""
    if poste["domaines_formation"]:
        axes.append(("Domaine", None if not domaine else
                     100.0 if any(correspond(domaine, d) for d in poste["domaines_formation"]) else 0.0))
    for q in poste["qualites"]:
        axes.append((f"{QUALITES[q]}", pourcentage(profil.get("entretien", {}).get(q), ATTENDU_ENTRETIEN)))
    return axes
