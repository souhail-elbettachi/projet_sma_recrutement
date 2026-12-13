"""Données fictives conçues pour provoquer des désaccords entre les agents."""

from . import base

POSTE = {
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
