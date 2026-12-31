"""Vingt CV fictifs et leurs bonnes réponses, pour mesurer la lecture des CV (voir mesurer_cv.py).

Quatre profils sont chacun présentés de cinq façons : simple, deux colonnes, dates à droite, anglais
et scanné. Les réponses suivent le CV à la lettre : une compétence citée sans niveau vaut « cité ».

    python cv_fictifs.py <dossier>     (enregistre les PDF)
"""

import io
import sys
from datetime import date
from pathlib import Path

import pdfplumber
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

DATE = date(2026, 12, 31)  # date de référence des CV (« présent », diplômes en cours)
CITE = "cité"
MISES_EN_PAGE = ("simple", "deux colonnes", "dates à droite", "anglais", "scanné")

PROFILS = [
    {   # étudiant en master, compétences sans niveau
        "reponses": {"nom": "Yassine Benali", "Python": CITE, "SQL": CITE, "Git": CITE, "Docker": CITE,
                     "annees": 0.5, "niveau": 3, "domaine": "Intelligence artificielle",
                     "themes": ["api", "données"], "certifications": []},
        "fr": {"titre": "Étudiant en Master Big Data et IA - recherche un stage de fin d'études",
               "profil": ["Étudiant motivé, à la recherche d'un stage de 6 mois à partir de février 2027."],
               "experience": [("Développeur stagiaire - Exemple SA", "07/2025 - 10/2025",
                               "Création d'une API en Python, déployée avec Docker"),
                              ("Stagiaire - Mairie Fictive", "07/2024 - 08/2024", "Saisie et contrôle de données")],
               "projets": ["Prédiction médicale : Python, scikit-learn", "Moteur de recherche : MongoDB, Git"],
               "formation": [("Master Big Data et Intelligence artificielle, Université Exemple", "2025 - 2027"),
                             ("Licence Informatique, Université Exemple", "2022 - 2025"),
                             ("BTS Systèmes informatiques, Lycée Exemple", "2022 - 2024")],
               "competences": ["Langages : Python, SQL, Java, C++", "Outils : Git, Docker, Linux"],
               "certifications": [], "langues": "Arabe, français, anglais (intermédiaire)"},
        "en": {"titre": "Master student in Big Data and AI, looking for an internship",
               "profil": ["Motivated student looking for a 6-month internship from February 2027."],
               "experience": [("Developer intern - Example Ltd", "Jul 2025 - Oct 2025",
                               "Built an API in Python, deployed with Docker"),
                              ("Intern - Fictional City Hall", "Jul 2024 - Aug 2024", "Data entry and checks")],
               "projets": ["Medical prediction: Python, scikit-learn", "Search engine: MongoDB, Git"],
               "formation": [("Master in Big Data and Artificial Intelligence, Example University", "2025 - 2027"),
                             ("Bachelor in Computer Science, Example University", "2022 - 2025")],
               "competences": ["Languages: Python, SQL, Java, C++", "Tools: Git, Docker, Linux"],
               "certifications": [], "langues": "Arabic, French, English (intermediate)"}},
    {   # développeuse confirmée, niveaux écrits
        "reponses": {"nom": "Nora El Amrani", "Python": 5, "SQL": 4, "Git": 3, "Docker": CITE,
                     "annees": 6.0, "niveau": 5, "domaine": "Génie logiciel",
                     "themes": ["web", "api"], "certifications": ["AWS", "Scrum"]},
        "fr": {"titre": "Développeuse Python senior",
               "profil": ["Développement d'applications robustes et travail en équipe."],
               "experience": [("Développeuse Python - Société Exemple", "Janvier 2023 - Présent",
                               "Application web et API de réservation, livrée avec Docker"),
                              ("Développeuse - Studio Fictif", "Janvier 2021 - Décembre 2022",
                               "Site web pour une école")],
               "projets": [],
               "formation": [("Master Génie logiciel, École Exemple", "2018 - 2020"),
                             ("Licence Informatique, Université Exemple", "2015 - 2018")],
               "competences": ["Python : expert", "SQL : avancé", "Git : intermédiaire"],
               "certifications": ["AWS Certified Developer (2024)", "Professional Scrum Master I (2023)"],
               "langues": "Français, anglais"},
        "en": {"titre": "Senior Python developer",
               "profil": ["Building reliable applications with a team."],
               "experience": [("Python developer - Example Company", "January 2023 - Present",
                               "Booking web application and API, shipped with Docker"),
                              ("Developer - Fictional Studio", "January 2021 - December 2022",
                               "School web site")],
               "projets": [],
               "formation": [("Master's degree in Software Engineering, Example School", "2018 - 2020"),
                             ("Bachelor in Computer Science, Example University", "2015 - 2018")],
               "competences": ["Python: expert", "SQL: advanced", "Git: intermediate"],
               "certifications": ["AWS Certified Developer (2024)", "Professional Scrum Master I (2023)"],
               "langues": "French, English"}},
    {   # analyste, Bac+3, notes sur 5
        "reponses": {"nom": "Mehdi Tazi", "Python": 3, "SQL": 5, "Git": None, "Docker": None,
                     "annees": 4.0, "niveau": 3, "domaine": "Statistiques",
                     "themes": ["données"], "certifications": ["Azure"]},
        "fr": {"titre": "Analyste reporting",
               "profil": ["Rigoureux et à l'aise avec les chiffres."],
               "experience": [("Analyste - Banque Exemple", "03/2024 - 12/2026",
                               "Contrôle des données clients, tableaux de bord"),
                              ("Assistant statisticien - Institut Fictif", "01/2023 - 02/2024",
                               "Enquêtes et rapports mensuels")],
               "projets": [],
               "formation": [("Licence Statistiques, Faculté Exemple", "2019 - 2022"),
                             ("Baccalauréat scientifique", "2019")],
               "competences": ["SQL 5/5", "Python 3/5", "Excel 4/5"],
               "certifications": ["Microsoft Certified: Azure Data Fundamentals"], "langues": "Arabe, français"},
        "en": {"titre": "Reporting analyst",
               "profil": ["Careful and good with numbers."],
               "experience": [("Analyst - Example Bank", "03/2024 - 12/2026",
                               "Customer data checks, dashboards"),
                              ("Statistics assistant - Fictional Institute", "01/2023 - 02/2024",
                               "Surveys and monthly reports")],
               "projets": [],
               "formation": [("Bachelor in Statistics, Example Faculty", "2019 - 2022"),
                             ("High school diploma", "2019")],
               "competences": ["SQL 5/5", "Python 3/5", "Excel 4/5"],
               "certifications": ["Microsoft Certified: Azure Data Fundamentals"], "langues": "Arabic, French"}},
    {   # reconversion : docteure en biologie, sans expérience datée en informatique
        "reponses": {"nom": "Salma Idrissi", "Python": 2, "SQL": None, "Git": CITE, "Docker": None,
                     "annees": 3.0, "niveau": 8, "domaine": "Biologie",
                     "themes": ["web"], "certifications": []},
        "fr": {"titre": "Chercheuse en reconversion vers le développement",
               "profil": ["Curieuse et méthodique."],
               "experience": [("Ingénieure de recherche - Laboratoire Exemple", "Septembre 2022 - Août 2025",
                               "Encadrement d'étudiants de licence, protocoles d'analyse")],
               "projets": ["Site web d'une association, suivi avec Git"],
               "formation": [("Doctorat Biologie, Université Exemple", "2019 - 2022"),
                             ("Master Biologie, Université Exemple", "2017 - 2019")],
               "competences": ["Python : bases", "Microscopie, rédaction scientifique"],
               "certifications": [], "langues": "Français, anglais, espagnol"},
        "en": {"titre": "Researcher moving into software development",
               "profil": ["Curious and methodical."],
               "experience": [("Research engineer - Example Laboratory", "September 2022 - August 2025",
                               "Supervised bachelor students, analysis protocols")],
               "projets": ["Web site for a charity, tracked with Git"],
               "formation": [("PhD in Biology, Example University", "2019 - 2022"),
                             ("Master in Biology, Example University", "2017 - 2019")],
               "competences": ["Python: basic", "Microscopy, scientific writing"],
               "certifications": [], "langues": "French, English, Spanish"}},
]

TITRES = {"fr": {"profil": "PROFIL", "experience": "EXPÉRIENCE PROFESSIONNELLE", "projets": "PROJETS",
                 "formation": "FORMATION", "competences": "COMPÉTENCES", "certifications": "CERTIFICATIONS",
                 "langues": "LANGUES", "contact": "CONTACT"},
          "en": {"profil": "PROFILE", "experience": "WORK EXPERIENCE", "projets": "PROJECTS",
                 "formation": "EDUCATION", "competences": "SKILLS", "certifications": "CERTIFICATIONS",
                 "langues": "LANGUAGES", "contact": "CONTACT"}}


class _Page:
    def __init__(self, sortie):
        self.c = canvas.Canvas(sortie, pagesize=A4)

    def ecrire(self, x, y, texte, taille=9.5, gras=False, droite=None):
        self.c.setFont("Helvetica-Bold" if gras else "Helvetica", taille)
        if droite:
            self.c.drawRightString(droite, y, texte)
        else:
            self.c.drawString(x, y, texte)


def _rubriques(p, x, y, cv, titres, cles, droite=None, compact=False):
    """Écrit des rubriques l'une sous l'autre ; `droite` aligne les dates au bord droit."""
    for cle in cles:
        contenu = cv[cle] if isinstance(cv[cle], list) else [cv[cle]]
        if not contenu:
            continue
        p.ecrire(x, y, titres[cle], 11, True)
        y -= 16
        for element in contenu:
            if isinstance(element, str):
                p.ecrire(x, y, element)
                y -= 14
                continue
            intitule, dates, *detail = element
            if droite:
                p.ecrire(x, y, intitule, gras=True)
                p.ecrire(0, y, dates, droite=droite)
            elif compact:
                p.ecrire(x, y, intitule, gras=True)
                y -= 13
                p.ecrire(x, y, dates)
            else:
                p.ecrire(x, y, f"{intitule}   {dates}", gras=True)
            y -= 13
            for d in detail:
                p.ecrire(x, y, d)
                y -= 15
        y -= 10
    return y


def pdf(profil: dict, mise_en_page: str) -> bytes:
    if mise_en_page == "scanné":
        return _scanner(pdf(profil, "deux colonnes"))
    langue = "en" if mise_en_page == "anglais" else "fr"
    cv, titres, nom = profil[langue], TITRES[langue], profil["reponses"]["nom"]
    sortie = io.BytesIO()
    p = _Page(sortie)
    if mise_en_page == "deux colonnes":
        p.ecrire(230, 790, nom.upper(), 18, True)
        p.ecrire(230, 772, cv["titre"], 10)
        cv = {**cv, "contact": ["contact@example.com", "Kénitra, Maroc"]}
        _rubriques(p, 35, 740, {**cv, "langues": cv["langues"].split(", ")}, titres, ["contact", "competences", "langues"])
        _rubriques(p, 230, 740, cv, titres, ["profil", "experience", "projets", "formation", "certifications"],
                   compact=True)
    else:
        p.ecrire(50, 790, nom, 18, True)
        p.ecrire(50, 772, cv["titre"], 10)
        p.ecrire(50, 757, "contact@example.com | +212 600 000 000 | Kénitra")
        ordre = ["profil", "experience", "projets", "formation", "competences", "certifications", "langues"]
        if mise_en_page == "dates à droite":
            ordre = ["competences", "experience", "formation", "projets", "certifications", "langues"]
        _rubriques(p, 50, 730, cv, titres, ordre, droite=545 if mise_en_page == "dates à droite" else None)
    p.c.save()
    return sortie.getvalue()


def _scanner(contenu: bytes) -> bytes:
    """Remplace la page par son image : le PDF ne contient plus de texte."""
    with pdfplumber.open(io.BytesIO(contenu)) as source:
        image = source.pages[0].to_image(resolution=130).original.convert("L")
    sortie = io.BytesIO()
    c = canvas.Canvas(sortie, pagesize=A4)
    c.drawImage(ImageReader(image), 0, 0, *A4)
    c.save()
    return sortie.getvalue()


def tous() -> list:
    """[(nom du CV, mise en page, contenu PDF, bonnes réponses)]"""
    return [(f"{p['reponses']['nom']} - {m}", m, pdf(p, m), p["reponses"]) for p in PROFILS for m in MISES_EN_PAGE]


if __name__ == "__main__":
    dossier = Path(sys.argv[1] if len(sys.argv) > 1 else "cv_fictifs")
    dossier.mkdir(exist_ok=True)
    for nom, _, contenu, _ in tous():
        (dossier / f"{nom}.pdf").write_bytes(contenu)
    print(f"20 CV enregistrés dans {dossier}")
