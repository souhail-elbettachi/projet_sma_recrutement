"""Huit CV fictifs de contrôle, aux styles variés, écrits après le lecteur et sans le régler dessus.

Le premier résultat obtenu est noté dans le README : c'est l'estimation la plus honnête de la lecture
par règles. Mêmes champs que cv_fictifs.py (voir mesurer_cv.py --controle).
"""

from cv_fictifs import CITE


def _r(nom, python, sql, git, docker, annees, niveau, domaine, themes, certifications):
    return {"nom": nom, "Python": python, "SQL": sql, "Git": git, "Docker": docker, "annees": annees,
            "niveau": niveau, "domaine": domaine, "themes": themes, "certifications": certifications}


CONTROLE = [
    ("""CURRICULUM VITAE
Hicham Ouazzani
28 ans - Rabat - hicham@example.com
Ingénieur logiciel
MES EXPÉRIENCES
Mars 2021 à aujourd'hui : Ingénieur logiciel chez Alpha Fictif
 - conception d'API REST en Python et PostgreSQL
 - mise en conteneurs avec Docker
Septembre 2019 à février 2021 : Développeur web chez Beta Fictif
MES ÉTUDES
2019 : Diplôme d'ingénieur d'État en informatique, École Exemple
2016 : Classes préparatoires
MES COMPÉTENCES
Python (expert), Git (confirmé), SQL (bon niveau), Docker""",
     _r("Hicham Ouazzani", 5, 3, 4, CITE, 7.3, 5, "Informatique", ["web", "api"], [])),
    ("""Fatima-Zahra Bennis
Data analyst junior
Tél : 06 00 00 00 00
Formation
Master 2 Statistiques et science des données - 2023/2025 - Université Exemple
Licence de mathématiques - 2020/2023
Expérience
Stage de fin d'études (6 mois, 2025) - Assurance Fictive : analyse de données clients avec SQL et Python
Compétences techniques
SQL ●●●●○
Python ●●●○○
Power BI ●●●●●
Certifications
Azure Data Fundamentals (DP-900)""",
     _r("Fatima-Zahra Bennis", 3, 4, None, None, 0.5, 5, "Statistiques", ["données"], ["Azure"])),
    ("""Karim LAHLOU
Technicien support
Expériences professionnelles
Technicien support, Gamma Fictif
De janvier 2018 à décembre 2024
Assistance aux utilisateurs, gestion du parc
Diplômes
DUT Informatique, 2017
Compétences
Windows, Linux, notions de Python, SQL
Langues
Français, arabe""",
     _r("Karim Lahlou", 1, CITE, None, None, 7.0, 2, "Informatique", [], [])),
    ("""Emma Johnson
Full-stack developer | emma@example.com
Summary
Developer with a taste for clean code.
Experience
Senior Developer, Delta Fake Ltd
06/2022 - present
- Built web apps and a public API in Python
- Docker and Git used daily
Developer, Omega Fake Ltd
09/2020 - 05/2022
Education
BSc Computer Science, Fake University, 2017-2020
Skills
Python (advanced), JavaScript (advanced), SQL (basic)
Certificates
AWS Certified Cloud Practitioner""",
     _r("Emma Johnson", 4, 2, CITE, CITE, 6.3, 3, "Informatique", ["web", "api"], ["AWS"])),
    ("""ZINEB CHRAIBI
Étudiante en 3ème année de licence informatique
PROFIL
Passionnée par le web, je cherche un stage de 2 mois.
PROJETS ACADÉMIQUES
Site web de covoiturage (Python, Django, Git)
Base de données d'une bibliothèque (SQL)
FORMATION
2024 - 2027 Licence Informatique, Faculté Exemple
2024 Baccalauréat sciences mathématiques
CENTRES D'INTÉRÊT
Lecture, natation""",
     _r("Zineb Chraibi", CITE, CITE, CITE, None, None, 0, "Informatique", ["web", "données"], [])),
    ("""Omar Bensaid
Chef de projet informatique
Expérience professionnelle
2020 - 2024   Chef de projet, Epsilon Fictif
              Pilotage de projets web, méthode Scrum
2016 - 2020   Développeur, Zeta Fictif
              Applications internes en Java et SQL
Formation
2014 - 2016   Master Génie logiciel, Université Exemple
Certifications
Certified ScrumMaster (CSM)
Outils : Jira, Git, SQL""",
     _r("Omar Bensaid", None, CITE, CITE, None, 8.0, 5, "Génie logiciel", ["web"], ["Scrum"])),
    ("""Leïla Mansouri - Développeuse back-end
Compétences clés
• Langages : Python (4/5), Go (2/5)
• Bases : PostgreSQL, SQL (4/5)
• DevOps : Docker (3/5), Kubernetes, Git (5/5)
Parcours professionnel
Développeuse back-end | Eta Fictif | depuis avril 2024
API de paiement, traitement de données bancaires
Développeuse | Thêta Fictif | avril 2022 - mars 2024
Parcours académique
Master en informatique | Université Exemple | 2020 - 2022""",
     _r("Leïla Mansouri", 4, 4, 5, 3, 4.8, 5, "Informatique", ["api", "données"], [])),
    ("""Anas Rami
Doctorant en intelligence artificielle
Expérience
Enseignant vacataire, Université Exemple, 10/2025 - 06/2026
Travaux pratiques de Python et d'algorithmique
Formation
Doctorat en intelligence artificielle (en cours), depuis 2025
Master Intelligence artificielle, 2023 - 2025
Compétences
Python : maîtrise ; SQL : notions ; Git ; Docker : intermédiaire
Publications
Un article sur la qualité des données (2026)""",
     _r("Anas Rami", 4, 1, CITE, 3, 0.8, 5, "Intelligence artificielle", ["données"], [])),
]
