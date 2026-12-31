"""Validation des profils avant enregistrement ou avant une session.

Chaque fonction renvoie la liste des erreurs, en français (liste vide = profil valide).
Une erreur détectée ici évite un plantage obscur au milieu de la négociation.
"""

from .evaluation import AGENTS, QUALITES


def _nombre(valeur) -> bool:
    return isinstance(valeur, (int, float)) and not isinstance(valeur, bool)


def _entier_entre(valeur, bas, haut) -> bool:
    return _nombre(valeur) and float(valeur).is_integer() and bas <= valeur <= haut


def _liste_de_textes(valeur) -> bool:
    return isinstance(valeur, list) and all(isinstance(x, str) for x in valeur)


def valider_poste(donnees: dict, categories=None) -> list:
    erreurs = []
    competences = donnees.get("competences")
    if not isinstance(competences, dict) or not competences:
        erreurs.append("indiquez au moins une compétence technique")
    else:
        if len({str(n).strip().lower() for n in competences}) < len(competences):
            erreurs.append("une compétence est présente deux fois")
        for nom, exigence in competences.items():
            if not str(nom).strip():
                erreurs.append("une compétence n'a pas de nom")
            elif not isinstance(exigence, dict) or not _entier_entre(exigence.get("niveau"), 1, 5):
                erreurs.append(f"compétence « {nom} » : le niveau requis doit être un entier de 1 à 5")
            elif not isinstance(exigence.get("obligatoire"), bool):
                erreurs.append(f"compétence « {nom} » : précisez si elle est obligatoire")
    if not _nombre(donnees.get("experience_min")) or donnees["experience_min"] < 0:
        erreurs.append("l'expérience minimale doit être un nombre positif")
    if not _entier_entre(donnees.get("niveau_etudes"), 0, 8):
        erreurs.append("le niveau d'études doit être un entier de Bac+0 à Bac+8")
    for champ, libelle in [("themes_projets", "thèmes de projets"), ("domaines_formation", "domaines de formation")]:
        if not _liste_de_textes(donnees.get(champ)):
            erreurs.append(f"les {libelle} doivent être une liste de textes")
    if "certifications_utiles" in donnees and not _liste_de_textes(donnees["certifications_utiles"]):
        erreurs.append("les certifications utiles doivent être une liste de textes")
    qualites = donnees.get("qualites")
    if not isinstance(qualites, dict) or set(qualites) - set(QUALITES):
        erreurs.append("qualités comportementales inconnues ou absentes")
    elif not all(_entier_entre(v, 1, 3) for v in qualites.values()):
        erreurs.append("l'importance d'une qualité doit être un entier de 1 à 3")
    poids = donnees.get("poids")
    if not isinstance(poids, dict) or set(poids) != set(AGENTS):
        erreurs.append("indiquez un poids pour chacun des quatre agents")
    elif not all(_nombre(v) and v > 0 for v in poids.values()):
        erreurs.append("les poids des agents doivent être strictement positifs")
    if "veto" in donnees and (not isinstance(donnees["veto"], list) or set(donnees["veto"]) - set(AGENTS)):
        erreurs.append("la liste des agents ayant un droit de veto est invalide")
    if categories is not None and donnees.get("categorie") not in categories:
        erreurs.append("catégorie inconnue")
    return erreurs


def valider_candidat(donnees: dict) -> list:
    """Les valeurs None signifient « non renseigné » et sont acceptées."""
    erreurs = []
    competences = donnees.get("competences")
    if not isinstance(competences, dict):
        erreurs.append("les compétences doivent être un dictionnaire")
    else:
        for nom, niveau in competences.items():
            if niveau is not None and not _entier_entre(niveau, 0, 5):
                erreurs.append(f"compétence « {nom} » : le niveau doit être un entier de 0 à 5")
    annees = donnees.get("annees_experience")
    if annees is not None and (not _nombre(annees) or not 0 <= annees <= 60):
        erreurs.append("les années d'expérience doivent être comprises entre 0 et 60")
    projets = donnees.get("projets")
    if not isinstance(projets, list) or not all(isinstance(p, dict) and _liste_de_textes(p.get("themes"))
                                                for p in projets):
        erreurs.append("chaque projet doit avoir une liste de thèmes")
    niveau = donnees.get("niveau_etudes")
    if niveau is not None and not _entier_entre(niveau, 0, 8):
        erreurs.append("le niveau d'études doit être un entier de Bac+0 à Bac+8")
    if not isinstance(donnees.get("domaine_etudes", ""), str):
        erreurs.append("le domaine de formation doit être un texte")
    if not _liste_de_textes(donnees.get("certifications")):
        erreurs.append("les certifications doivent être une liste de textes")
    entretien = donnees.get("entretien")
    if not isinstance(entretien, dict) or set(entretien) - set(QUALITES):
        erreurs.append("grille d'entretien invalide")
    elif not all(v is None or _entier_entre(v, 1, 5) for v in entretien.values()):
        erreurs.append("les notes d'entretien doivent être des entiers de 1 à 5")
    return erreurs
