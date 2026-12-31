"""Mesure la lecture des CV sur les 20 CV fictifs de cv_fictifs.py.

    python mesurer_cv.py                lecture par règles
    python mesurer_cv.py --ia           lecture par IA (réglages : variables d'environnement
                                        ou .streamlit/secrets.toml, jamais dans le dépôt)
    python mesurer_cv.py --ia --details affiche aussi chaque erreur
    python mesurer_cv.py --controle     28 autres CV en 3 lots (texte seul, par règles)

Chaque CV compte 12 champs : nom, 4 compétences, années (à 0,5 près), niveau d'études, domaine,
3 thèmes et certifications. Un champ laissé vide alors que le CV donne l'information est une erreur.
"""

import argparse
import os
import sys
import time
import tomllib
from pathlib import Path

from cv_controle import CONTROLE, CONTROLE_DIFFICILE, CONTROLE_FINAL
from cv_fictifs import CITE, DATE, MISES_EN_PAGE, tous
from recrutement import demonstration
from recrutement.evaluation import correspond
from recrutement.lecture_cv import CvIllisible, IaIndisponible, ia_configuree, lire_cv, lire_par_regles, simple

POSTE = demonstration.POSTE


def comparer(lu: dict | None, attendu: dict) -> dict:
    """{champ: (juste ?, lu, attendu)}"""
    if lu is None:  # CV refusé : tout est à saisir à la main
        champs = ["nom", *POSTE["competences"], "annees", "niveau", "domaine",
                  *(f"thème {t}" for t in POSTE["themes_projets"]), "certifications"]
        return {c: (False, "CV refusé", "") for c in champs}
    d = lu["donnees"]
    resultat = {"nom": (simple(lu["nom"]) == simple(attendu["nom"]), lu["nom"], attendu["nom"])}
    for c in POSTE["competences"]:
        valeur = d["competences"][c]
        valeur = CITE if valeur is None and c in lu["estimations"] else valeur
        resultat[c] = (valeur == attendu[c], valeur, attendu[c])
    annees = d["annees_experience"]
    resultat["annees"] = (annees is None if attendu["annees"] is None else
                          annees is not None and abs(annees - attendu["annees"]) <= 0.5, annees, attendu["annees"])
    resultat["niveau"] = (d["niveau_etudes"] == attendu["niveau"], d["niveau_etudes"], attendu["niveau"])
    resultat["domaine"] = (correspond(d["domaine_etudes"], attendu["domaine"]), d["domaine_etudes"], attendu["domaine"])
    themes = d["projets"][0]["themes"]
    for t in POSTE["themes_projets"]:
        resultat[f"thème {t}"] = ((t in themes) == (t in attendu["themes"]), t in themes, t in attendu["themes"])
    resultat["certifications"] = (set(d["certifications"]) == set(attendu["certifications"]),
                                  d["certifications"], attendu["certifications"])
    return resultat


def mesurer(avec_ia: bool = False, pause: float = 0, details: bool = False) -> dict:
    """{mise en page: [réponses justes, total]} ; « total » pour l'ensemble."""
    bilan = {m: [0, 0] for m in (*MISES_EN_PAGE, "total")}
    for i, (nom, mise_en_page, contenu, attendu) in enumerate(tous()):
        if avec_ia and i:
            time.sleep(pause)
        try:
            lu = lire_cv(contenu, POSTE, avec_ia, DATE, repli=False)
        except CvIllisible:
            lu = None
        champs = comparer(lu, attendu)
        for cle in (mise_en_page, "total"):
            bilan[cle][0] += sum(juste for juste, _, _ in champs.values())
            bilan[cle][1] += len(champs)
        if details:
            for champ, (juste, valeur, bonne) in champs.items():
                if not juste:
                    print(f"  {nom} · {champ} : lu {valeur!r}, attendu {bonne!r}")
    return bilan


def controler(details: bool = False, cvs=CONTROLE) -> tuple:
    """(champs justes, total) sur les CV de contrôle."""
    justes = total = 0
    for texte, attendu in cvs:
        champs = comparer(lire_par_regles(texte, POSTE, DATE), attendu)
        justes += sum(juste for juste, _, _ in champs.values())
        total += len(champs)
        for champ, (juste, valeur, bonne) in champs.items():
            if details and not juste:
                print(f"  {attendu['nom']} · {champ} : lu {valeur!r}, attendu {bonne!r}")
    return justes, total


def main() -> int:
    analyse = argparse.ArgumentParser(description="Fiabilité de la lecture des CV")
    analyse.add_argument("--ia", action="store_true")
    analyse.add_argument("--details", action="store_true")
    analyse.add_argument("--pause", type=float, default=7, help="secondes entre deux appels à l'IA (quota)")
    analyse.add_argument("--controle", action="store_true")
    options = analyse.parse_args()
    if options.controle:
        for nom, cvs in (("Lot 1", CONTROLE), ("Lot 2, difficile", CONTROLE_DIFFICILE), ("Lot 3", CONTROLE_FINAL)):
            justes, total = controler(options.details, cvs)
            print(f"{nom}, lecture par règles : {justes}/{total} ({100 * justes / total:.1f} %)")
        return 0
    secrets = Path(__file__).parent / ".streamlit" / "secrets.toml"
    if options.ia and secrets.exists():
        for cle, valeur in tomllib.loads(secrets.read_text(encoding="utf-8")).items():
            if cle.startswith("IA_"):
                os.environ.setdefault(cle, str(valeur))
    os.environ["IA_SECOURS"] = ""  # un seul modèle mesuré à la fois
    if options.ia and not ia_configuree():
        print("IA non configurée : définissez IA_URL, IA_MODELE et IA_CLE.", file=sys.stderr)
        return 1
    try:
        bilan = mesurer(options.ia, options.pause, options.details)
    except IaIndisponible as erreur:
        print(f"Mesure arrêtée, IA indisponible : {erreur}.", file=sys.stderr)
        return 1
    print(f"Lecture par {'IA (' + os.environ['IA_MODELE'] + ')' if options.ia else 'règles'}\n")
    print("| Mise en page | Champs justes | Taux |\n|---|---|---|")
    for cle, (justes, total) in bilan.items():
        print(f"| {cle} | {justes}/{total} | {100 * justes / total:.1f} % |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
