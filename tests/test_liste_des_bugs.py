"""Un test par problème relevé sur le site le 31/12/2026 (les numéros sont ceux de la liste).

Les points d'affichage 18 à 23 sont contrôlés ici autant que possible sans navigateur.
"""

import io
import re
import time
from datetime import date
from pathlib import Path

import pytest
from reportlab.pdfgen import canvas
from streamlit.testing.v1 import AppTest

from recrutement import base, demonstration, espaces
from recrutement.lecture_cv import classer_lignes, lire_cv, lire_par_regles, niveau_annonce, simple
from recrutement.vote import classer

RACINE = Path(__file__).parent.parent
SOURCE = (RACINE / "app.py").read_text(encoding="utf-8")
POSTE = demonstration.POSTE
JOUR = date(2026, 12, 31)


@pytest.fixture(autouse=True)
def base_temporaire(tmp_path, monkeypatch):
    monkeypatch.setenv("BASE_RECRUTEMENT", str(tmp_path / "test.db"))
    monkeypatch.setattr(base, "base_du_visiteur", None)


def lire(texte):
    return lire_par_regles(texte, POSTE, JOUR)


def deux_colonnes(gauche, droite):
    sortie = io.BytesIO()
    page = canvas.Canvas(sortie)
    for x, lignes in ((40, gauche), (330, droite)):
        for i, ligne in enumerate(lignes):
            page.drawString(x, 800 - 14 * i, ligne)
    page.save()
    return sortie.getvalue()


def test_01_deux_colonnes():
    lu = lire_cv(deux_colonnes(
        ["OMAR TAZI", "EXPÉRIENCE", "Data analyst - Fictif SA", "Mars 2022 - Présent", "Rapports SQL",
         "Assistant - Test SARL", "Sept. 2019 à Févr. 2022"],
        ["CONTACT", "omar@example.com", "FORMATION", "Ingénieur d'État Informatique", "2014 - 2019", "COMPÉTENCES",
         "Python : expert"]), POSTE, aujourd_hui=JOUR)
    assert lu["nom"] == "OMAR TAZI" and lu["donnees"]["annees_experience"] == 7.3


def test_01_nom_en_tete_de_la_colonne_de_droite():
    sortie = io.BytesIO()
    page = canvas.Canvas(sortie)
    page.setFont("Helvetica-Bold", 22)
    page.drawString(220, 785, "LINA FASSI")
    page.setFont("Helvetica", 10)
    for x, lignes in ((25, ["CONTACT", "Rabat", "COMPÉTENCES", "SQL : avancé", "LANGUES", "Arabe, français"]),
                      (220, ["EXPÉRIENCE", "Analyste - Banque Démo", "01/2022 - 12/2023", "FORMATION",
                             "Master Statistiques", "2019 - 2021"])):
        for i, ligne in enumerate(lignes):
            page.drawString(x, 730 - 15 * i, ligne)
    page.save()
    lu = lire_cv(sortie.getvalue(), POSTE, aujourd_hui=JOUR)
    assert lu["nom"] == "LINA FASSI" and lu["donnees"]["annees_experience"] == 2.0


def test_01_dates_a_droite_et_sous_titre_long():
    """« … recherche un stage de fin d'études » ne doit pas faire croire à une seconde colonne."""
    sortie = io.BytesIO()
    page = canvas.Canvas(sortie)
    for i, (texte, dates) in enumerate([
            ("Adam Cherkaoui", ""), ("Étudiant en Master Informatique, recherche un stage de fin d'études", ""),
            ("Formation", ""), ("Master Informatique", "2025 - 2027"), ("Licence Informatique", "2022 - 2025"),
            ("Stages", ""), ("Stagiaire développeur", "06/2025 - 08/2025"), ("Compétences", ""), ("Python", "")]):
        page.drawString(50, 780 - 16 * i, texte)
        page.drawRightString(545, 780 - 16 * i, dates)
    page.save()
    d = lire_cv(sortie.getvalue(), POSTE, aujourd_hui=JOUR)["donnees"]
    assert d["annees_experience"] == 0.2 and d["niveau_etudes"] == 3


def test_02_competence_sans_niveau_estimee():
    assert lire("Compétences\nPython, Git\nProjets\nSite en Python")["estimations"] == {"Python": 3, "Git": 2}


@pytest.mark.parametrize("ligne, niveau", [("Maîtrise de Python", 4), ("Bon niveau en Python", 3),
                                           ("Python 80 %", 4), ("Python ★★★★", 4)])
def test_03_niveaux(ligne, niveau):
    assert niveau_annonce(ligne, "Python") == niveau


def test_04_master_en_cours():
    lu = lire("Formation\nMaster Informatique 2025 - 2027\nLicence Informatique 2022 - 2025")
    assert lu["donnees"]["niveau_etudes"] == 3 and any("en cours" in r for r in lu["remarques"])


def test_05_encadrement_n_est_pas_un_diplome():
    assert lire("Expérience\nEncadrement d'un doctorat")["donnees"]["niveau_etudes"] is None


@pytest.mark.parametrize("ligne, annees", [("Dev depuis 2022", 5.0), ("Dev 1er juillet 2023 - 31 août 2023", 0.2)])
def test_06_dates(ligne, annees):
    assert lire(f"Expérience\n{ligne}")["donnees"]["annees_experience"] == annees


def test_06_annee_seule_signalee():
    lu = lire("Expérience\nDéveloppeur, 2023")
    assert lu["donnees"]["annees_experience"] is None and any("Durée inconnue" in r for r in lu["remarques"])


def test_07_projets_et_experiences():
    assert lire("Projets et expériences\nDev 01/2020 - 12/2021")["donnees"]["annees_experience"] == 2.0


def test_08_metier_avant_le_nom():
    assert lire("Développeur Python\nNora Alaoui")["nom"] == "Nora Alaoui"


def test_09_anglais():
    d = lire("Sara Smith\nWork experience\nDeveloper Jan 2020 - Present\nEducation\nMaster's degree in Computer "
             "Science 2017 - 2019\nSkills\nPython (advanced)")["donnees"]
    assert (d["annees_experience"], d["niveau_etudes"], d["domaine_etudes"], d["competences"]["Python"]) \
        == (7.0, 5, "Informatique", 4)


# 10 (CV scanné) : test_cv_scanne_lu_par_ocr_sans_ia et test_ia_lit_un_cv_scanne_et_le_signale

def test_11_phrases_recollees_et_bonne_rubrique():
    texte = ("Profil\nMachine Learning avec les bibliothèques XGBoost et (scikit-\nlearn), déploiement avec Docker\n"
             "Projets\nAPI livrée avec Docker")
    assert ("resume", "Machine Learning avec les bibliothèques XGBoost et (scikit-learn), déploiement avec Docker") \
        in classer_lignes(texte)
    assert lire(texte)["preuves"]["Docker"] == "API livrée avec Docker"


def test_12_et_si_change_le_premier():
    votes = {a: {"C1": 80, "C2": 60} for a in ("technique", "experience", "formation")}
    votes["comportemental"] = {"C1": 20, "C2": 90}
    poids = {"technique": 1, "experience": 1, "formation": 1, "comportemental": 5}
    assert classer("pondere", votes, poids)[0][0] == "C2"
    onglet = SOURCE.split("with onglets[5]:")[1].split("with onglets[6]:")[0]
    assert 'classer("pondere", votes, essai, exclus)' in onglet  # sans priorité au consensus


def test_13_18_21_page_et_compteur():
    page = AppTest.from_file(str(RACINE / "app.py"), default_timeout=60).run()
    assert not page.exception and [m.value for m in page.sidebar.metric] == ["8", "60", "0"]
    assert SOURCE.index("navigation.run()") < SOURCE.index('c3.metric("Sessions"')  # compté après la page
    assert 'url_path="postes", default=True' not in SOURCE
    for appel in re.findall(r"st\.multiselect\(.*?\n\s*\n|st\.multiselect\(.*?\)\n", SOURCE, re.S):
        assert "placeholder" in appel


def test_14_competence_en_double():
    niveau = {"niveau": 3, "obligatoire": False}
    with pytest.raises(base.DonneesInvalides):
        base.ajouter_poste("Testeur", {**POSTE, "competences": {"Selenium": niveau, "selenium": niveau}})


def test_15_recherche_sans_accent():
    assert simple("ingenieur") in simple("Ingénieur DevOps") and "simple(recherche)" in SOURCE


def test_16_supprimer_une_session():
    base.supprimer("sessions", base.enregistrer_session("Poste", {"noms": {}}))
    assert base.sessions() == []


def test_17_donnees_separees_par_visiteur(tmp_path, monkeypatch):
    monkeypatch.setattr(espaces, "DOSSIER", tmp_path / "espaces")
    a, b = espaces.nouvel_identifiant(), espaces.nouvel_identifiant()
    monkeypatch.setattr(base, "base_du_visiteur", lambda: espaces.chemin(a))
    demonstration.charger()
    monkeypatch.setattr(base, "base_du_visiteur", lambda: espaces.chemin(b))
    assert base.postes() == []
    monkeypatch.setattr(base, "base_du_visiteur", lambda: espaces.chemin(a))
    assert len(base.postes()) == 1


@pytest.mark.parametrize("identifiant", ["../recrutement", "", None, "ABCDEF0123456789", "0" * 17])
def test_17_identifiant_controle(identifiant):
    with pytest.raises(ValueError):
        espaces.chemin(identifiant)


def test_17_espaces_seulement_en_ligne_et_effaces_apres_sept_jours(tmp_path, monkeypatch):
    assert not espaces.heberge("http://localhost:8501/postes") and not espaces.heberge(None)
    assert espaces.heberge("https://exemple.streamlit.app/postes")
    monkeypatch.setattr(espaces, "DOSSIER", tmp_path)
    vieux, recent = tmp_path / "a.db", tmp_path / "b.db"
    vieux.touch(), recent.touch()
    import os
    os.utime(vieux, (time.time() - 8 * 24 * 3600,) * 2)
    espaces.nettoyer()
    assert not vieux.exists() and recent.exists()


def test_22_accord_unanime_dans_tous_les_onglets():
    assert len(re.findall(r'statut\((?:c|cible), exclus, s\["consensus"\]\)', SOURCE)) == 4
