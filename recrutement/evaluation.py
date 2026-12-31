"""Évaluation par domaine : chaque fonction n'utilise que les données de son domaine.

Chaque évaluation renvoie une note (0 à 100), une justification, des réserves et la
liste des données inconnues. Une réserve est un argument que l'agent pourra opposer
pendant la négociation.

Donnée manquante : une valeur absente ou None est « inconnue ». Elle est retirée du
calcul (la note se fait sur les seules données connues) au lieu de compter comme la
pire valeur. Exception : une compétence obligatoire inconnue compte pour moitié et donne une
réserve majeure « à vérifier », sinon il serait plus avantageux de la cacher que d'avouer un
niveau faible. Si rien n'est renseigné dans un domaine, la note est neutre.
"""

import re
import unicodedata
from difflib import SequenceMatcher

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

NOTE_NEUTRE = 50.0  # note donnée quand aucune donnée du domaine n'est connue
VALEUR_PRUDENTE = 0.5  # part retenue pour une compétence obligatoire non renseignée

_MOTS_VIDES = {"de", "du", "des", "la", "le", "les", "et", "en", "d", "l", "a"}

# Expressions qui forment un seul terme : (mots, terme). Elles évitent que « Réseaux »
# corresponde à « Réseaux sociaux » et relient les sigles à leur forme longue.
_EXPRESSIONS = [
    ("reseaux sociaux", "reseauxsociaux"),
    ("intelligence artificielle", "ia"),
    ("machine learning", "ml"),
    ("apprentissage automatique", "ml"),
    ("ressource humaine", "rh"),
    ("genie logiciel", "genielogiciel"),
]


# ---------------------------------------------------------------------------
# Correspondance souple entre libellés (thèmes, domaines, certifications)
# ---------------------------------------------------------------------------

def _mots(texte: str) -> list:
    """Minuscules, sans accents, sans mots vides, pluriel simple retiré."""
    simple = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode().lower()
    mots = [m for m in re.findall(r"[a-z0-9+#]+", simple) if m not in _MOTS_VIDES]
    phrase = f" {' '.join(m[:-1] if len(m) > 3 and m.endswith('s') else m for m in mots)} "
    for expression, terme in _EXPRESSIONS:
        phrase = phrase.replace(f" {expression} ", f" {terme} ")
    return phrase.split()


def correspond(a: str, b: str) -> bool:
    """Vrai si deux libellés désignent la même chose.

    « API » = « apis », « Données » = « donnees », « Informatique » ⊂ « Génie informatique ».
    """
    ma, mb = _mots(a), _mots(b)
    if not ma or not mb:
        return False
    # « CFA niveau 1 » et « CFA niveau 2 » sont différents ; « Python » et « Python 3 » non
    chiffres_a, chiffres_b = ({m for m in x if m.isdigit()} for x in (ma, mb))
    if chiffres_a and chiffres_b and chiffres_a != chiffres_b:
        return False
    court, long_ = sorted((ma, mb), key=len)
    if set(court) <= set(long_):
        return True
    return SequenceMatcher(None, " ".join(ma), " ".join(mb)).ratio() >= 0.85


def _trouve(libelle: str, liste) -> bool:
    return any(correspond(libelle, x) for x in liste)


# ---------------------------------------------------------------------------
# Outils communs
# ---------------------------------------------------------------------------

def _reserve(gravite: str, texte: str) -> dict:
    return {"gravite": gravite, "texte": texte}


def _moyenne(parts: list) -> float | None:
    """Moyenne pondérée (sur 100) des parts connues : [(poids, valeur entre 0 et 1 ou None)]."""
    connues = [(p, v) for p, v in parts if v is not None]
    total = sum(p for p, _ in connues)
    return 100 * sum(p * v for p, v in connues) / total if total else None


def _resultat(note: float | None, justification: str, reserves: list, inconnues: list) -> dict:
    if inconnues:
        justification += " ; non renseigné : " + ", ".join(inconnues)
    if note is None:
        note, justification = NOTE_NEUTRE, justification + " (aucune donnée connue : note neutre)"
    return {"note": round(note, 1), "justification": justification, "reserves": reserves, "inconnues": inconnues}


# ---------------------------------------------------------------------------
# Évaluateurs
# ---------------------------------------------------------------------------

def evaluer_technique(poste: dict, candidat: dict) -> dict:
    """85 % : couverture du niveau requis ; 15 % : niveau absolu."""
    parts, reserves, forts, inconnues = [], [], [], []
    connue = any(candidat["competences"].get(n) is not None for n in poste["competences"])
    for nom, exigence in poste["competences"].items():
        niveau = candidat["competences"].get(nom)
        requis, obligatoire = exigence["niveau"], exigence["obligatoire"]
        poids = 2 if obligatoire else 1
        if niveau is None:
            inconnues.append(nom)
            if obligatoire:
                parts.append((poids, VALEUR_PRUDENTE))
                reserves.append(_reserve("majeure", f"compétence obligatoire « {nom} » non renseignée (à vérifier)"))
            continue
        parts.append((poids, 0.85 * min(niveau / requis, 1) + 0.15 * niveau / 5))
        if niveau >= requis:
            forts.append(f"{nom} {niveau}/5")
        elif obligatoire:
            gravite = "bloquante" if requis - niveau >= 2 else "majeure"
            reserves.append(_reserve(gravite, f"compétence obligatoire « {nom} » : {niveau}/5 pour {requis}/5 requis"))
    if not poste["competences"]:
        note = 100.0
    else:
        note = _moyenne(parts) if connue else None
    justification = "au niveau attendu en " + ", ".join(forts) if forts else "aucune compétence au niveau attendu"
    return _resultat(note, justification, reserves, inconnues)


def evaluer_experience(poste: dict, candidat: dict) -> dict:
    """60 % : années d'expérience ; 40 % : thèmes couverts par les projets."""
    minimum, annees = poste["experience_min"], candidat.get("annees_experience")
    reserves, inconnues = [], []
    if annees is None:
        part_annees = None
        inconnues.append("années d'expérience")
    else:
        part_annees = min(annees / minimum, 1) if minimum else 1.0
        if minimum and annees < minimum:
            gravite = "bloquante" if annees < minimum / 2 else "majeure"
            reserves.append(_reserve(gravite, f"{annees:g} an(s) d'expérience pour {minimum:g} demandé(s)"))
    themes = poste["themes_projets"]
    vus = [t for p in candidat.get("projets", []) for t in p.get("themes", [])]
    communs = [t for t in themes if _trouve(t, vus)]
    part_projets = len(communs) / len(themes) if themes else 1.0
    if annees is None and not vus:  # rien de renseigné : la note sera neutre
        part_projets = None
        inconnues.append("projets")
    elif themes and not communs:
        reserves.append(_reserve("majeure", "aucun projet en lien avec le poste"))
    duree = "durée inconnue" if annees is None else f"{annees:g} an(s) d'expérience"
    justification = f"{duree}, thèmes de projets couverts : {', '.join(communs) or 'aucun'}"
    return _resultat(_moyenne([(0.6, part_annees), (0.4, part_projets)]), justification, reserves, inconnues)


def evaluer_formation(poste: dict, candidat: dict) -> dict:
    """60 % : niveau d'études ; 25 % : domaine ; 15 % : certifications utiles au poste."""
    requis, niveau = poste["niveau_etudes"], candidat.get("niveau_etudes")
    domaines = poste["domaines_formation"]
    domaine = (candidat.get("domaine_etudes") or "").strip()
    utiles = poste.get("certifications_utiles") or []
    certifications = candidat.get("certifications", [])
    pertinentes = [c for c in certifications if _trouve(c, utiles)] if utiles else certifications
    reserves, inconnues = [], []

    if niveau is None:
        part_niveau = None
        inconnues.append("niveau d'études")
    else:
        part_niveau = min(niveau / requis, 1) if requis else 1.0
        if niveau < requis:
            gravite = "bloquante" if requis - niveau >= 2 else "majeure"
            reserves.append(_reserve(gravite, f"niveau Bac+{niveau} pour Bac+{requis} demandé"))
    if not domaines:
        part_domaine = 1.0
    elif not domaine:
        part_domaine = None
        inconnues.append("domaine de formation")
    else:
        part_domaine = float(_trouve(domaine, domaines))
        if not part_domaine:
            reserves.append(_reserve("mineure", f"formation hors domaine ({domaine})"))
    rien = niveau is None and not domaine and not certifications
    note = None if rien else _moyenne([(60, part_niveau), (25, part_domaine), (15, min(len(pertinentes), 3) / 3)])

    etudes = "niveau inconnu" if niveau is None else f"Bac+{niveau}"
    certifs = (f"{len(pertinentes)} certification(s) utile(s) sur {len(certifications)}" if utiles
               else f"{len(certifications)} certification(s)")
    justification = f"{etudes} en {domaine or 'domaine inconnu'}, {certifs}"
    return _resultat(note, justification, reserves, inconnues)


def evaluer_comportemental(poste: dict, candidat: dict) -> dict:
    """Moyenne pondérée des notes d'un entretien structuré (échelle de 1 à 5)."""
    parts, reserves, inconnues, details = [], [], [], []
    entretien = candidat.get("entretien", {})
    for cle, importance in poste["qualites"].items():
        valeur = entretien.get(cle)
        libelle = QUALITES[cle].lower()
        if valeur is None:
            inconnues.append(libelle)
            continue
        parts.append((importance, (valeur - 1) / 4))
        details.append(f"{libelle} {valeur}/5")
        if valeur <= 2:
            gravite = "bloquante" if importance == 3 and valeur == 1 else "majeure"
            reserves.append(_reserve(gravite, f"{libelle} observé(e) à {valeur}/5 en entretien"))
    note = _moyenne(parts) if poste["qualites"] else 100.0
    return _resultat(note, ", ".join(details) or "entretien non évalué", reserves, inconnues)


EVALUATEURS = {
    "technique": evaluer_technique,
    "experience": evaluer_experience,
    "formation": evaluer_formation,
    "comportemental": evaluer_comportemental,
}
