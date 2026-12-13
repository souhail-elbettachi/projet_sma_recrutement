"""Évaluation par domaine : chaque fonction n'utilise que les données de son domaine.

Chaque évaluation renvoie une note (0 à 100), une justification et des réserves.
Une réserve est un argument que l'agent pourra opposer pendant la négociation.
"""

# Identifiant technique -> nom affiché
AGENTS = {
    "technique": "Agent Technique",
    "experience": "Agent Expérience",
    "formation": "Agent Formation",
    "comportemental": "Agent Compétences Comportementales",
}

QUALITES = {
    "communication": "Communication",
    "travail_equipe": "Travail en équipe",
    "resolution_problemes": "Résolution de problèmes",
    "adaptabilite": "Adaptabilité",
}

# Gravité d'une réserve -> pénalité maximale (en points)
PENALITES = {"mineure": 5, "majeure": 10, "bloquante": 20}


def _reserve(gravite: str, texte: str) -> dict:
    return {"gravite": gravite, "texte": texte}


def _resultat(note: float, justification: str, reserves: list) -> dict:
    return {"note": round(note, 1), "justification": justification, "reserves": reserves}


def evaluer_technique(poste: dict, candidat: dict) -> dict:
    """85 % : couverture du niveau requis ; 15 % : niveau absolu."""
    total, poids_total, reserves, forts = 0.0, 0, [], []
    for nom, exigence in poste["competences"].items():
        niveau = candidat["competences"].get(nom, 0)
        requis, obligatoire = exigence["niveau"], exigence["obligatoire"]
        poids = 2 if obligatoire else 1
        total += poids * (0.85 * min(niveau / requis, 1) + 0.15 * niveau / 5)
        poids_total += poids
        if niveau >= requis:
            forts.append(f"{nom} {niveau}/5")
        elif obligatoire:
            gravite = "bloquante" if requis - niveau >= 2 else "majeure"
            reserves.append(_reserve(gravite, f"compétence obligatoire « {nom} » : {niveau}/5 pour {requis}/5 requis"))
    note = 100 * total / poids_total if poids_total else 100.0
    justification = "au niveau attendu en " + ", ".join(forts) if forts else "aucune compétence au niveau attendu"
    return _resultat(note, justification, reserves)


def evaluer_experience(poste: dict, candidat: dict) -> dict:
    """60 % : années d'expérience ; 40 % : thèmes couverts par les projets."""
    minimum, annees = poste["experience_min"], candidat["annees_experience"]
    part_annees = min(annees / minimum, 1) if minimum else 1.0
    themes = {t.lower() for t in poste["themes_projets"]}
    vus = {m.lower() for p in candidat["projets"] for m in p["themes"]}
    communs = sorted(themes & vus)
    part_projets = len(communs) / len(themes) if themes else 1.0
    reserves = []
    if minimum and annees < minimum:
        gravite = "bloquante" if annees < minimum / 2 else "majeure"
        reserves.append(_reserve(gravite, f"{annees:g} an(s) d'expérience pour {minimum:g} demandé(s)"))
    if themes and not communs:
        reserves.append(_reserve("majeure", "aucun projet en lien avec le poste"))
    justification = f"{annees:g} an(s) d'expérience, thèmes de projets couverts : {', '.join(communs) or 'aucun'}"
    return _resultat(100 * (0.6 * part_annees + 0.4 * part_projets), justification, reserves)


def evaluer_formation(poste: dict, candidat: dict) -> dict:
    """60 % : niveau d'études ; 25 % : domaine ; 15 % : certifications."""
    requis, niveau = poste["niveau_etudes"], candidat["niveau_etudes"]
    domaines = [d.lower() for d in poste["domaines_formation"]]
    bon_domaine = not domaines or candidat["domaine_etudes"].lower() in domaines
    certifications = len(candidat["certifications"])
    note = 60 * (min(niveau / requis, 1) if requis else 1) + 25 * bon_domaine + 15 * min(certifications, 3) / 3
    reserves = []
    if niveau < requis:
        gravite = "bloquante" if requis - niveau >= 2 else "majeure"
        reserves.append(_reserve(gravite, f"niveau Bac+{niveau} pour Bac+{requis} demandé"))
    if not bon_domaine:
        reserves.append(_reserve("mineure", f"formation hors domaine ({candidat['domaine_etudes']})"))
    justification = f"Bac+{niveau} en {candidat['domaine_etudes']}, {certifications} certification(s)"
    return _resultat(note, justification, reserves)


def evaluer_comportemental(poste: dict, candidat: dict) -> dict:
    """Moyenne pondérée des notes d'un entretien structuré (échelle de 1 à 5)."""
    total, poids_total, reserves = 0.0, 0, []
    for cle, importance in poste["qualites"].items():
        valeur = candidat["entretien"].get(cle, 1)
        total += importance * (valeur - 1) / 4
        poids_total += importance
        if valeur <= 2:
            gravite = "bloquante" if importance == 3 and valeur == 1 else "majeure"
            reserves.append(_reserve(gravite, f"{QUALITES[cle].lower()} observé(e) à {valeur}/5 en entretien"))
    note = 100 * total / poids_total if poids_total else 100.0
    justification = ", ".join(f"{QUALITES[c].lower()} {candidat['entretien'].get(c, 1)}/5" for c in poste["qualites"])
    return _resultat(note, justification, reserves)


EVALUATEURS = {
    "technique": evaluer_technique,
    "experience": evaluer_experience,
    "formation": evaluer_formation,
    "comportemental": evaluer_comportemental,
}
