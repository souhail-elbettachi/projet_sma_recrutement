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


# Second contrôle, plus difficile : formats de dates, diplômes et niveaux écrits autrement, rubriques
# inhabituelles, pièges. Écrit d'un seul jet avant toute exécution.
CONTROLE_DIFFICILE = [
    ("""Youssef HAKIMI
Développeur Full Stack
EXPERIENCES
01.2022 - 03.2024 | Développeur | Alpha Démo
Développement d'une application web et de ses API
Depuis 04.2024 | Lead développeur | Beta Démo
Python, Docker, Git au quotidien
DIPLOMES ET FORMATIONS
2021 Master 2 en Génie logiciel - Université Exemple
2019 Licence en informatique
COMPETENCES INFORMATIQUES
Python ****
SQL ***
Docker **""",
     _r("Youssef Hakimi", 4, 3, CITE, 2, 5.0, 5, "Génie logiciel", ["web", "api"], [])),
    ("""Mme Khadija Berrada
Née le 12/03/1995
Objectif : poste de data engineer
Parcours professionnel
Nov. 2022 – à ce jour
Data engineer, Gamma Démo
Pipelines de données, SQL avancé
Oct. 2019 – Oct. 2022
Développeuse BI, Delta Démo
Etudes
Ingénieur diplômé en informatique, École Exemple, promotion 2019
Savoir-faire techniques
- Python (niveau avancé)
- SQL (niveau expert)
- Docker (débutant)""",
     _r("Khadija Berrada", 4, 5, None, 1, 7.3, 5, "Informatique", ["données"], [])),
    ("""Sami Kettani
sami@example.com
FORMATION ACADÉMIQUE
Bac +5 Informatique (obtenu en 2022)
Bac +3 Informatique (obtenu en 2020)
EXPÉRIENCES EN ENTREPRISE
Consultant data | Epsilon Démo | Rabat
De septembre 2022 à ce jour
Migration de bases de données
CONNAISSANCES
Très bonne maîtrise de SQL
Connaissances de base en Python
Git""",
     _r("Sami Kettani", 2, 4, CITE, None, 4.3, 5, "Informatique", ["données"], [])),
    ("""Inès Sqalli
Ingénieure logiciel
Compétences
Langages            Python, Java
Bases de données    SQL, MongoDB
Outils              Git, Docker
Expérience
Ingénieure logiciel chez Zeta Démo (2021 - 2025)
Refonte du site web en Python
Formation
Cycle ingénieur en génie logiciel (2018 - 2021)
Certifications et formations complémentaires
Scrum Master PSM I (2023)
AWS Cloud Practitioner (2022)""",
     _r("Inès Sqalli", CITE, CITE, CITE, CITE, 4.0, 5, "Génie logiciel", ["web"], ["AWS", "Scrum"])),
    ("""Mohammed Amine Ziani
Etudiant en 2ème année de cycle ingénieur
STAGES ET PROJETS
Stage PFA, Eta Démo, juillet 2025 - août 2025
Mise en place d'une API REST avec Python
Projet : tableau de bord web (JavaScript, SQL)
FORMATION
Cycle ingénieur informatique, École Exemple, depuis 2024
Classes préparatoires, 2022 - 2024
Baccalauréat sciences mathématiques, 2022
LANGAGES ET OUTILS
Python, SQL, Git""",
     _r("Mohammed Amine Ziani", CITE, CITE, CITE, None, 0.2, 0, "Informatique", ["web", "api"], [])),
    ("""NADIA EL FILALI
Responsable qualité logicielle
À PROPOS DE MOI
10 ans d'expérience dans les tests logiciels
MON PARCOURS
Thêta Démo - Responsable qualité - 2019 / 2026
Iota Démo - Testeuse - 2016 / 2019
MA FORMATION
Licence professionnelle Informatique - 2016
MES OUTILS
SQL : 70%
Python : 40%
Git : 60%""",
     _r("Nadia El Filali", 2, 4, 3, None, 10.0, 3, "Informatique", [], [])),
    ("""Hugo Lefèvre
Développeur backend Python/Docker
Expérience
Kappa Démo
Développeur backend
2022 - aujourd'hui
Services de paiement, API interne
Lambda Démo
Développeur
2020 - 2022
Education
DUT informatique, 2018-2020
Stack technique
Python : 5 ans, SQL : 3 ans, Docker, Git""",
     _r("Hugo Lefèvre", CITE, CITE, CITE, CITE, 7.0, 2, "Informatique", ["api"], [])),
    ("""Oumaima Rahmouni
Data Scientist
EXPERIENCE
Data Scientist, Mu Demo — Sep 2023 to Present
Machine learning models on customer data with Python
Data Analyst, Nu Demo — Feb 2021 to Aug 2023
SQL reporting
EDUCATION
MSc in Statistics, Example University (2020)
BSc in Mathematics (2018)
TECHNICAL SKILLS
Expert in Python; good knowledge of SQL; Git
CERTIFICATIONS
Microsoft Certified: Azure Data Scientist Associate""",
     _r("Oumaima Rahmouni", 5, 3, CITE, None, 5.9, 5, "Statistiques", ["données"], ["Azure"])),
    ("""Reda Bouzidi
Administrateur réseaux
PARCOURS
2017-2026 Administrateur réseaux, Xi Démo
Supervision, scripts Python, sauvegardes de données
FORMATION
2015-2017 DTS Réseaux et systèmes, Institut Exemple
COMPÉTENCES
Réseaux : expert
Python : notions
Docker : en cours d'apprentissage""",
     _r("Reda Bouzidi", 1, None, None, CITE, 9.0, 2, "Réseaux", ["données"], [])),
    ("""Salma Ait Lahcen
Développeuse web
Expériences
- Développeuse web, Omicron Démo : 15/01/2023 - 30/06/2025
- Stagiaire, Pi Démo : 01/02/2022 - 31/07/2022
Formation
- Master Informatique, 2020-2022
- Encadrement bénévole d'élèves de licence, 2021
Projets personnels
- Bot de veille : Python, Docker
Compétences
JavaScript (avancé), Python (intermédiaire), MySQL""",
     _r("Salma Ait Lahcen", 3, None, None, CITE, 3.0, 5, "Informatique", ["web"], [])),
    ("""Taha Mernissi
Analyste programmeur
Résumé
Diplômé d'un master, je cherche un poste stable. Je connais bien Scrum et Azure sans certification.
Historique professionnel
Analyste programmeur, Rho Démo (mars 2020 - décembre 2024)
Programmes internes en Python et SQL
Cursus
Master Mathématiques appliquées, Université Exemple, 2017-2019
Compétences
Python - confirmé
SQL - confirmé""",
     _r("Taha Mernissi", 4, 4, None, None, 4.8, 5, "Mathématiques", [], [])),
    ("""Lamia Chaoui
E-mail : lamia@example.com
Expérience professionnelle
Assistante administrative, Sigma Démo, 2018 - 2023
Accueil et classement
Formation
Licence Droit, Faculté Exemple, 2015 - 2018
Reconversion : formation développeur web, 6 mois, 2024
Compétences
Bureautique, bases de Python, Git (notions)""",
     _r("Lamia Chaoui", 2, None, 1, None, 5.0, 3, "Droit", [], [])),
]


# Troisième contrôle, écrit après les corrections du deuxième et mesuré une seule fois avant d'être touché.
CONTROLE_FINAL = [
    ("""Bilal Naciri
Software developer
Casablanca | bilal@example.com
Professional experience
Software developer at Tau Demo (May 2022 - present)
Maintains a REST API written in Python
Intern at Upsilon Demo (Feb 2021 - Jul 2021)
Education
Master of Computer Science, Example University, 2019 - 2021
Technical skills
Python: advanced; SQL: intermediate; Git: advanced; Docker: beginner""",
     _r("Bilal Naciri", 4, 3, 4, 1, 5.2, 5, "Informatique", ["api"], [])),
    ("""AICHA SEBTI
Chargée de reporting
EXPÉRIENCES PROFESSIONNELLES
Depuis janvier 2021 : Chargée de reporting, Phi Démo
Consolidation des données de vente
De mars 2018 à décembre 2020 : Assistante de gestion, Chi Démo
FORMATIONS
2017 : Licence en gestion, Faculté Exemple
COMPÉTENCES
SQL (3/5) - Python (2/5) - Excel (5/5)
CERTIFICATIONS
Microsoft Azure Fundamentals AZ-900""",
     _r("Aicha Sebti", 2, 3, None, None, 8.8, 3, "Gestion", ["données"], ["Azure"])),
    ("""Mehdi Skalli
Ingénieur DevOps
Profil
Ingénieur DevOps passionné par l'automatisation.
Expérience
Ingénieur DevOps, Psi Démo
Juin 2020 - Aujourd'hui
Conteneurs Docker, scripts Python, dépôts Git
Formation
Diplôme d'ingénieur, Réseaux et télécoms, École Exemple
2017 - 2020
Compétences
Docker ●●●●●
Git ●●●●○
Python ●●●○○
Certifications
AWS Certified Solutions Architect""",
     _r("Mehdi Skalli", 3, None, 4, 5, 6.6, 5, "Réseaux", [], ["AWS"])),
    ("""Rim Tahiri
Étudiante en licence professionnelle développement web
Formation
Licence professionnelle Informatique (en cours)
BTS Développement des systèmes d'information, 2023 - 2025
Projets réalisés
Boutique en ligne : site web en PHP et SQL
Gestion de notes : Python, Git
Stage
Omega Démo, avril 2025 - mai 2025, saisie de données
Compétences
HTML, CSS, PHP, SQL, Python, Git""",
     _r("Rim Tahiri", CITE, CITE, CITE, None, 0.2, 2, "Informatique", ["web", "données"], [])),
    ("""Jean-Marc Dubois
Développeur Java
Compétences techniques
Java : expert
SQL : confirmé
Docker : bonnes connaissances
Expérience professionnelle
Développeur Java - Alpha Test - 09/2015 à 12/2022
Développeur Java senior - Beta Test - 01/2023 à 12/2026
Diplôme
DUT Informatique - 2013 à 2015
Loisirs
Photographie, web radio""",
     _r("Jean-Marc Dubois", None, 4, None, 3, 11.3, 2, "Informatique", [], [])),
    ("""Hanae Lamrani
Doctorante
Expérience professionnelle
Ingénieure d'études, Gamma Test, 2019 - 2022
Analyse de données expérimentales avec Python
Formation
Doctorat Physique, Université Exemple, 2022 - 2027
Master Physique, Université Exemple, 2017 - 2019
Compétences
Maîtrise de Python, notions de SQL, Git""",
     _r("Hanae Lamrani", 4, 1, CITE, None, 3.0, 5, "Physique", ["données"], [])),
    ("""Othmane Rifai
Technicien helpdesk
Résumé
Technicien rigoureux, 4 ans d'expérience.
Expériences
Technicien helpdesk, Delta Test, 2022 - 2026
Études
Bac+2 Réseaux informatiques, Institut Exemple, 2021
Outils
Windows, Linux, notions de SQL""",
     _r("Othmane Rifai", None, 1, None, None, 4.0, 2, "Réseaux", [], [])),
    ("""Yasmina Kabbaj | Développeuse Python
Rabat, Maroc
Expériences professionnelles
Développeuse Python | Epsilon Test | 10/2023 - présent
• API de gestion de stock, tests automatisés
• Intégration continue avec Git et Docker
Développeuse web | Zeta Test | 07/2021 - 09/2023
Formation
Master Génie logiciel | Université Exemple | 2019 - 2021
Compétences
Python 90% | SQL 60% | Git 80% | Docker 50%
Certifications
Certified ScrumMaster""",
     _r("Yasmina Kabbaj", 5, 3, 4, 3, 5.5, 5, "Génie logiciel", ["web", "api"], ["Scrum"])),
]
