"""Données fictives.

- `charger()` : un scénario pédagogique, conçu pour provoquer des désaccords entre les agents.
- `charger_aleatoire()` : un poste par modèle (plusieurs catégories) avec des candidats aléatoires,
  pour tester rapidement. Avec la même graine, on obtient toujours les mêmes données.
"""

import random

from . import base
from .evaluation import QUALITES

POSTE = {
    "categorie": "Informatique",
    "competences": {
        "Python": {"niveau": 4, "obligatoire": True},
        "SQL": {"niveau": 3, "obligatoire": True},
        "Git": {"niveau": 3, "obligatoire": False},
        "Docker": {"niveau": 2, "obligatoire": False},
    },
    "experience_min": 3,
    "themes_projets": ["web", "api", "données"],
    "niveau_etudes": 5,
    "domaines_formation": ["Informatique", "Génie logiciel"],
    "certifications_utiles": ["AWS", "Azure", "Scrum", "Kubernetes"],
    "qualites": {"communication": 2, "travail_equipe": 3, "resolution_problemes": 3, "adaptabilite": 1},
    "poids": {"technique": 4, "experience": 3, "formation": 1, "comportemental": 2},
}


def _candidat(competences, annees, themes, niveau, domaine, certifications, entretien):
    return {
        "competences": dict(zip(["Python", "SQL", "Git", "Docker"], competences)),
        "annees_experience": annees,
        "projets": [{"titre": "Projet principal", "themes": themes}],
        "niveau_etudes": niveau,
        "domaine_etudes": domaine,
        "certifications": certifications,
        "entretien": dict(zip(["communication", "travail_equipe", "resolution_problemes", "adaptabilite"], entretien)),
    }


CANDIDATS = {
    # Excellent techniquement, difficultés en équipe
    "Amine (fictif)": _candidat([5, 5, 4, 4], 4, ["web", "api", "données"], 5, "Informatique", ["AWS"], [2, 2, 5, 3]),
    # Profil équilibré
    "Salma (fictive)": _candidat([4, 3, 4, 2], 3, ["web", "api"], 5, "Génie logiciel", ["Scrum"], [4, 4, 4, 4]),
    # Très diplômée, peu d'expérience
    "Yasmine (fictive)": _candidat([4, 4, 3, 2], 1, ["données"], 8, "Informatique", ["AWS", "Azure", "Scrum"], [5, 4, 4, 5]),
    # Très expérimenté, compétence obligatoire insuffisante
    "Omar (fictif)": _candidat([2, 4, 5, 3], 8, ["web", "api", "données"], 3, "Informatique", [], [4, 5, 3, 3]),
}


def charger() -> int:
    """Insère le poste de démonstration et ses quatre candidats."""
    poste_id = base.ajouter_poste("Développeur Python (démonstration)", POSTE)
    for nom, profil in CANDIDATS.items():
        base.ajouter_candidat(poste_id, nom, profil)
    return poste_id


# ---------------------------------------------------------------------------
# Données aléatoires
# ---------------------------------------------------------------------------

CERTIFICATIONS = {
    "Informatique": ["AWS", "Azure", "Scrum", "Linux LPIC", "Kubernetes"],
    "Finance": ["CFA niveau 1", "DSCG", "ACCA", "Excel avancé"],
    "Marketing": ["Google Analytics", "HubSpot", "Meta Blueprint"],
    "Ressources humaines": ["Droit social", "Gestion de la paie", "Coaching"],
    "Ingénierie": ["PMP", "BIM", "Sécurité chantier"],
}


def _modele(titre, categorie, competences, experience_min, themes, niveau_etudes, domaines, qualites, poids):
    """competences : (nom, niveau requis, obligatoire) ; qualites et poids : tuples dans l'ordre des agents."""
    return titre, {
        "categorie": categorie,
        "competences": {n: {"niveau": v, "obligatoire": o} for n, v, o in competences},
        "experience_min": experience_min,
        "themes_projets": themes,
        "niveau_etudes": niveau_etudes,
        "domaines_formation": domaines,
        "certifications_utiles": CERTIFICATIONS.get(categorie, []),
        "qualites": dict(zip(QUALITES, qualites)),
        "poids": dict(zip(["technique", "experience", "formation", "comportemental"], poids)),
    }


MODELES = [
    _modele("Ingénieur DevOps", "Informatique",
            [("Linux", 4, True), ("Docker", 3, True), ("CI/CD", 3, False), ("Python", 2, False)],
            2, ["infrastructure", "automatisation", "cloud"], 5, ["Informatique", "Réseaux"],
            (2, 3, 3, 2), (4, 3, 1, 2)),
    _modele("Analyste de données", "Informatique",
            [("SQL", 4, True), ("Python", 3, False), ("Statistiques", 3, False), ("Visualisation", 3, False)],
            1, ["données", "reporting"], 5, ["Informatique", "Statistiques", "Mathématiques"],
            (3, 2, 3, 1), (3, 2, 2, 2)),
    _modele("Analyste financier", "Finance",
            [("Modélisation financière", 4, True), ("Excel", 4, True), ("Comptabilité", 3, False),
             ("Analyse de risques", 3, False)],
            3, ["budget", "évaluation", "reporting"], 5, ["Finance", "Comptabilité", "Économie"],
            (2, 2, 3, 1), (4, 3, 2, 1)),
    _modele("Comptable", "Finance",
            [("Comptabilité générale", 4, True), ("Fiscalité", 3, False), ("Excel", 3, False),
             ("Logiciel comptable", 2, False)],
            2, ["clôture", "fiscalité", "audit"], 3, ["Comptabilité", "Finance"],
            (2, 2, 3, 1), (3, 3, 2, 1)),
    _modele("Chargé de marketing digital", "Marketing",
            [("Réseaux sociaux", 4, True), ("SEO", 3, False), ("Analytics", 3, False), ("Rédaction", 3, False)],
            2, ["campagnes", "contenu", "réseaux sociaux"], 3, ["Marketing", "Communication"],
            (3, 2, 2, 3), (3, 3, 1, 3)),
    _modele("Chargé de recrutement", "Ressources humaines",
            [("Sourcing", 4, True), ("Entretien structuré", 3, False), ("Droit du travail", 3, False),
             ("SIRH", 2, False)],
            2, ["recrutement", "intégration"], 5, ["Ressources humaines", "Psychologie"],
            (3, 3, 2, 2), (2, 3, 2, 4)),
    _modele("Ingénieur génie civil", "Ingénierie",
            [("Conception", 4, True), ("AutoCAD", 3, False), ("Gestion de chantier", 3, False), ("Normes", 3, False)],
            3, ["bâtiment", "infrastructure"], 5, ["Génie civil"],
            (2, 3, 3, 2), (4, 3, 2, 2)),
]

DOMAINES_HORS = ["Droit", "Biologie", "Lettres", "Gestion", "Physique"]

PRENOMS = [
    ("Anas", False), ("Badr", False), ("Hamza", False), ("Ilyas", False), ("Karim", False),
    ("Mehdi", False), ("Nabil", False), ("Reda", False), ("Tarik", False), ("Walid", False),
    ("Zakaria", False), ("Youssef", False), ("Adam", False), ("Ayoub", False), ("Soufiane", False),
    ("Hajar", True), ("Imane", True), ("Kenza", True), ("Lina", True), ("Meryem", True),
    ("Nadia", True), ("Oumaima", True), ("Rania", True), ("Sara", True), ("Soukaina", True),
    ("Zineb", True), ("Chaimae", True), ("Ghita", True), ("Houda", True), ("Ikram", True),
]


def _borne(valeur, bas, haut):
    return max(bas, min(haut, valeur))


def _noms_libres(existants: set, nombre: int, rng: random.Random) -> list:
    """Noms fictifs jamais utilisés pour ce poste (un numéro s'ajoute si la liste est épuisée)."""
    ordre = list(PRENOMS)
    rng.shuffle(ordre)
    noms, rang = [], 1
    while len(noms) < nombre:
        for prenom, feminin in ordre:
            nom = f"{prenom if rang == 1 else f'{prenom} {rang}'} ({'fictive' if feminin else 'fictif'})"
            if nom not in existants and len(noms) < nombre:
                noms.append(nom)
        rang += 1
    return noms


def candidat_aleatoire(poste: dict, rng: random.Random) -> dict:
    """Profil fictif plausible pour ce poste : les niveaux gravitent autour des exigences."""
    themes = poste["themes_projets"]
    domaines = poste["domaines_formation"]
    certifications = CERTIFICATIONS.get(poste.get("categorie"), [])
    domaine = rng.choice(domaines) if domaines and rng.random() < 0.7 else rng.choice(DOMAINES_HORS)
    return {
        "competences": {n: _borne(round(rng.gauss(e["niveau"] - 0.3, 1.3)), 0, 5)
                        for n, e in poste["competences"].items()},
        "annees_experience": round(rng.uniform(0, 2 * poste["experience_min"] + 3) * 2) / 2,
        "projets": [{"titre": "Projet principal", "themes": rng.sample(themes, rng.randint(0, len(themes)))}],
        "niveau_etudes": _borne(poste["niveau_etudes"] + rng.choice([-2, -1, 0, 0, 1, 2, 3]), 2, 8),
        "domaine_etudes": domaine,
        "certifications": rng.sample(certifications, rng.randint(0, min(2, len(certifications)))),
        "entretien": {q: rng.choices([1, 2, 3, 4, 5], weights=[1, 2, 4, 4, 3])[0] for q in QUALITES},
    }


def ajouter_candidats_aleatoires(poste_id: int, nombre: int, rng: random.Random | None = None) -> list:
    """Ajoute `nombre` candidats fictifs au poste ; renvoie leurs identifiants."""
    rng = rng or random.Random()
    poste = next(p for p in base.postes() if p["id"] == poste_id)
    existants = {c["nom"] for c in base.candidats(poste_id)}
    return [base.ajouter_candidat(poste_id, nom, candidat_aleatoire(poste, rng))
            for nom in _noms_libres(existants, nombre, rng)]


def charger_aleatoire(candidats_par_poste: int = 8, graine: int | None = None) -> list:
    """Ajoute un poste par modèle (plusieurs catégories) avec des candidats aléatoires."""
    rng = random.Random(graine)
    ids = []
    for titre, donnees in MODELES:
        poste_id = base.ajouter_poste(titre, donnees)
        ajouter_candidats_aleatoires(poste_id, candidats_par_poste, rng)
        ids.append(poste_id)
    return ids


def charger_tout(candidats_par_poste: int = 8, graine: int | None = None) -> list:
    """Scénario pédagogique + postes aléatoires. Renvoie les identifiants des postes."""
    return [charger()] + charger_aleatoire(candidats_par_poste, graine)
