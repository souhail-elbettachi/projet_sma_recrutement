"""Valeurs proposées dans les formulaires (intitulés, compétences, thèmes, domaines, certifications).

Ce sont des suggestions : l'utilisateur peut toujours saisir une autre valeur. Les valeurs
déjà enregistrées dans la base sont ajoutées aux suggestions, pour être réutilisées telles
quelles (ce qui facilite aussi la correspondance entre poste et candidat).
"""

from . import base

CATALOGUE = {
    "titres": {
        "Informatique": ["Développeur Python", "Développeur web full stack", "Ingénieur DevOps", "Analyste de données",
                         "Data scientist", "Administrateur systèmes et réseaux", "Ingénieur cybersécurité",
                         "Chef de projet informatique"],
        "Finance": ["Analyste financier", "Comptable", "Contrôleur de gestion", "Auditeur", "Trésorier",
                    "Chargé de clientèle bancaire"],
        "Marketing": ["Chargé de marketing digital", "Chef de produit", "Community manager", "Responsable SEO",
                      "Chargé de communication"],
        "Ressources humaines": ["Chargé de recrutement", "Gestionnaire de paie", "Responsable formation",
                                "Responsable RH"],
        "Ingénierie": ["Ingénieur génie civil", "Ingénieur mécanique", "Ingénieur électrique", "Ingénieur qualité",
                       "Ingénieur méthodes"],
        "Autre": ["Assistant administratif", "Chargé de projet", "Commercial"],
    },
    "competences": {
        "Informatique": ["Python", "SQL", "Java", "JavaScript", "TypeScript", "React", "Django", "Git", "Docker",
                         "Kubernetes", "Linux", "CI/CD", "Cloud AWS", "Statistiques", "Machine learning",
                         "Visualisation", "Réseaux", "Sécurité informatique", "Tests logiciels"],
        "Finance": ["Modélisation financière", "Excel", "Comptabilité", "Comptabilité générale", "Fiscalité",
                    "Analyse de risques", "Contrôle de gestion", "Logiciel comptable", "Audit", "Normes IFRS"],
        "Marketing": ["Réseaux sociaux", "SEO", "SEA", "Analytics", "Rédaction", "Emailing", "Gestion de marque",
                      "Création graphique"],
        "Ressources humaines": ["Sourcing", "Entretien structuré", "Droit du travail", "SIRH", "Paie",
                                "Gestion des talents", "Formation"],
        "Ingénierie": ["Conception", "AutoCAD", "Gestion de chantier", "Normes", "SolidWorks", "Calcul de structures",
                       "Gestion de projet", "Lean"],
        "Autre": ["Bureautique", "Gestion de projet", "Négociation", "Anglais", "Français"],
    },
    "themes": {
        "Informatique": ["web", "api", "données", "infrastructure", "automatisation", "cloud", "mobile", "sécurité",
                         "intelligence artificielle", "reporting"],
        "Finance": ["budget", "évaluation", "reporting", "clôture", "fiscalité", "audit", "trésorerie",
                    "fusions-acquisitions"],
        "Marketing": ["campagnes", "contenu", "réseaux sociaux", "lancement de produit", "étude de marché",
                      "e-commerce"],
        "Ressources humaines": ["recrutement", "intégration", "formation", "paie", "marque employeur",
                                "gestion des compétences"],
        "Ingénierie": ["bâtiment", "infrastructure", "production", "maintenance", "qualité", "énergie"],
        "Autre": ["gestion de projet", "relation client", "organisation"],
    },
    "domaines": {
        "Informatique": ["Informatique", "Génie logiciel", "Réseaux", "Statistiques", "Mathématiques",
                         "Intelligence artificielle"],
        "Finance": ["Finance", "Comptabilité", "Économie", "Gestion"],
        "Marketing": ["Marketing", "Communication", "Commerce"],
        "Ressources humaines": ["Ressources humaines", "Psychologie", "Droit"],
        "Ingénierie": ["Génie civil", "Génie mécanique", "Génie électrique", "Génie industriel"],
        "Autre": ["Gestion", "Droit", "Lettres", "Biologie", "Physique"],
    },
    "certifications": {
        "Informatique": ["AWS", "Azure", "Scrum", "Linux LPIC", "Kubernetes", "Google Cloud", "CompTIA Security+",
                         "ITIL"],
        "Finance": ["CFA niveau 1", "DSCG", "ACCA", "Excel avancé", "AMF"],
        "Marketing": ["Google Analytics", "HubSpot", "Meta Blueprint", "Google Ads"],
        "Ressources humaines": ["Droit social", "Gestion de la paie", "Coaching", "SHRM"],
        "Ingénierie": ["PMP", "BIM", "Sécurité chantier", "Lean Six Sigma", "ISO 9001"],
        "Autre": ["TOEIC", "PMP", "Scrum"],
    },
}


def valeurs_enregistrees(type_: str) -> list:
    """Valeurs déjà saisies dans la base pour ce type de champ."""
    postes = base.postes()
    if type_ == "titres":
        return [p["titre"] for p in postes]
    if type_ == "competences":
        return [n for p in postes for n in p["competences"]]
    valeurs = []
    for p in postes:
        valeurs += {"themes": p.get("themes_projets", []), "domaines": p.get("domaines_formation", []),
                    "certifications": p.get("certifications_utiles", [])}[type_]
        for c in base.candidats(p["id"]):
            if type_ == "themes":
                valeurs += [t for projet in c.get("projets", []) for t in projet.get("themes", [])]
            elif type_ == "domaines":
                valeurs.append(c.get("domaine_etudes") or "")
            else:
                valeurs += c.get("certifications", [])
    return valeurs


def suggestions(type_: str, categorie: str | None = None, prioritaires=(), enregistrees: bool = True) -> list:
    """Liste sans doublon (casse ignorée) : d'abord `prioritaires` (valeurs actuelles ou du poste),
    puis le catalogue de la catégorie, les autres catégories et les valeurs déjà enregistrées."""
    resultat, vus = [], set()

    def ajouter(valeurs):
        for v in valeurs:
            v = (v or "").strip()
            if v and v.lower() not in vus:
                vus.add(v.lower())
                resultat.append(v)

    ajouter(prioritaires)
    ajouter(CATALOGUE[type_].get(categorie, []))
    for valeurs in CATALOGUE[type_].values():
        ajouter(valeurs)
    if enregistrees:
        ajouter(valeurs_enregistrees(type_))
    return resultat
