"""Import de candidats depuis un fichier CSV ou Excel.

Une ligne par candidat. Colonnes : voir `colonnes(poste)` ; une cellule vide signifie
« non renseigné ». Les listes (thèmes, certifications) sont séparées par « | » ou « , ».
"""

import io
import re

import pandas as pd

from .evaluation import QUALITES
from .validation import valider_candidat

FIXES = {
    "nom": "Nom ou pseudonyme (obligatoire)",
    "annees_experience": "Années d'expérience",
    "niveau_etudes": "Niveau d'études (Bac+)",
    "domaine_etudes": "Domaine de formation",
    "themes_projets": "Thèmes des projets (séparés par |)",
    "certifications": "Certifications (séparées par |)",
}


def colonnes(poste: dict) -> list:
    return [*FIXES, *(f"competence:{n}" for n in poste["competences"]), *(f"entretien:{q}" for q in QUALITES)]


def modele(poste: dict, format_: str) -> bytes:
    """Fichier vide (en-têtes seulement) à remplir : format_ = "csv" ou "xlsx"."""
    tableau = pd.DataFrame(columns=colonnes(poste))
    if format_ == "csv":
        return tableau.to_csv(index=False, sep=";").encode("utf-8-sig")
    sortie = io.BytesIO()
    tableau.to_excel(sortie, index=False)
    return sortie.getvalue()


def _nombre(texte: str, champ: str, erreurs: list, entier: bool):
    if texte == "":
        return None
    try:
        valeur = float(texte.replace(",", "."))
    except ValueError:
        erreurs.append(f"{champ} : « {texte} » n'est pas un nombre")
        return None
    if entier:
        if not valeur.is_integer():
            erreurs.append(f"{champ} : « {texte} » doit être un entier")
            return None
        return int(valeur)
    return valeur


def _liste(texte: str) -> list:
    return [x.strip() for x in re.split(r"[|,]", texte) if x.strip()]


def decoder(contenu: bytes) -> str:
    """Texte d'un CSV : UTF-8, sinon Windows-1252 (Excel en français enregistre ainsi)."""
    try:
        return contenu.decode("utf-8-sig")
    except UnicodeDecodeError:
        return contenu.decode("cp1252", errors="replace")


def lire(contenu: bytes, nom_fichier: str, poste: dict, noms_existants=()) -> list:
    """Analyse le fichier. Renvoie une entrée par ligne :
    {"ligne", "nom", "donnees", "erreurs"} (erreurs vide = ligne importable)."""
    if nom_fichier.lower().endswith((".xlsx", ".xls")):
        tableau = pd.read_excel(io.BytesIO(contenu), dtype=str)
    else:
        texte = decoder(contenu)
        tableau = pd.read_csv(io.StringIO(texte), sep=None, engine="python", dtype=str)
    tableau = tableau.fillna("")
    tableau.columns = [str(c).strip().lower() for c in tableau.columns]
    if "nom" not in tableau.columns:
        return [{"ligne": 1, "nom": "", "donnees": None,
                 "erreurs": ["colonne « nom » absente : utilisez le modèle proposé"]}]

    competences_poste = {n.lower(): n for n in poste["competences"]}
    vus = {n.lower() for n in noms_existants}
    resultats = []
    for i, rangee in enumerate(tableau.to_dict("records"), start=2):  # ligne 1 = en-têtes
        cellule = {k: str(v).strip() for k, v in rangee.items()}
        if not any(cellule.values()):
            continue
        erreurs = []
        nom = cellule.get("nom", "")
        if not nom:
            erreurs.append("nom manquant")
        elif nom.lower() in vus:
            erreurs.append("nom déjà utilisé pour ce poste")
        vus.add(nom.lower())
        competences = {n: None for n in poste["competences"]}
        entretien = {q: None for q in QUALITES}
        for colonne, texte in cellule.items():
            if colonne.startswith("competence:"):
                nom_c = competences_poste.get(colonne.split(":", 1)[1].strip())
                if nom_c:
                    competences[nom_c] = _nombre(texte, nom_c, erreurs, entier=True)
            elif colonne.startswith("entretien:"):
                q = colonne.split(":", 1)[1].strip()
                if q in QUALITES:
                    entretien[q] = _nombre(texte, QUALITES[q], erreurs, entier=True)
        donnees = {
            "competences": competences,
            "annees_experience": _nombre(cellule.get("annees_experience", ""), "années d'expérience", erreurs, False),
            "projets": [{"titre": "Projets", "themes": _liste(cellule.get("themes_projets", ""))}],
            "niveau_etudes": _nombre(cellule.get("niveau_etudes", ""), "niveau d'études", erreurs, True),
            "domaine_etudes": cellule.get("domaine_etudes", ""),
            "certifications": _liste(cellule.get("certifications", "")),
            "entretien": entretien,
        }
        erreurs += valider_candidat(donnees)
        resultats.append({"ligne": i, "nom": nom, "donnees": donnees, "erreurs": erreurs})
    return resultats
