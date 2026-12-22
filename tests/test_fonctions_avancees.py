"""Tests : suivi en direct, radar profil/poste, import CSV/Excel."""

import subprocess
import sys
from pathlib import Path

import pytest

from recrutement import base, demonstration, importation
from recrutement.presentation import axes_radar, phrase_progres

RACINE = Path(__file__).parent.parent


@pytest.fixture(autouse=True)
def base_temporaire(tmp_path, monkeypatch):
    monkeypatch.setenv("BASE_RECRUTEMENT", str(tmp_path / "test.db"))


# --- Suivi en direct ------------------------------------------------------------

def test_phrases_de_progression():
    noms = {"C1": "Amine", "C2": "Salma"}
    assert "Agent Technique → Amine" in phrase_progres(
        {"etape": "propositions", "tour": 1, "propositions": {"technique": "C1"}}, noms)
    assert "Salma 4/4" in phrase_progres({"etape": "positions", "tour": 2, "acceptations": {"C1": 1, "C2": 4}}, noms)
    assert "Salma" in phrase_progres({"etape": "consensus", "tour": 2, "candidat": "C2"}, noms)


def test_la_session_diffuse_sa_progression_puis_son_numero():
    poste_id = demonstration.charger()
    execution = subprocess.run([sys.executable, str(RACINE / "lancer_session.py"), str(poste_id)],
                               capture_output=True, text=True, timeout=90)
    lignes = execution.stdout.strip().splitlines()
    etapes = [l.split('"etape": "')[1].split('"')[0] for l in lignes if l.startswith("PROGRES ")]
    assert etapes[0] == "demande" and etapes[-1] == "vote" and "consensus" in etapes
    assert lignes[-1].isdigit()
    session = base.sessions()[0]
    assert set(session["profils"]) == set(session["noms"]) and "competences" in session["poste"]


# --- Radar ------------------------------------------------------------------------

def test_axes_du_radar():
    poste = demonstration.POSTE
    salma = demonstration.CANDIDATS["Salma (fictive)"]
    axes = dict(axes_radar(poste, salma))
    assert axes["Python"] == 100.0 and axes["Docker"] == 100.0
    assert axes["Années d'expérience"] == 100.0
    assert axes["Thèmes de projets"] == pytest.approx(66.7)
    assert axes["Communication"] == 100.0  # 4/5 = niveau attendu
    yasmine = dict(axes_radar(poste, demonstration.CANDIDATS["Yasmine (fictive)"]))
    assert yasmine["Niveau d'études"] == 150.0  # plafonné
    inconnu = dict(axes_radar(poste, {**salma, "competences": {"Python": None}}))
    assert inconnu["Python"] is None and inconnu["SQL"] is None


# --- Import ------------------------------------------------------------------------

def test_modeles_contiennent_les_colonnes_du_poste():
    poste = demonstration.POSTE
    entetes = importation.modele(poste, "csv").decode("utf-8-sig").strip().split(";")
    assert entetes == importation.colonnes(poste) and "competence:Python" in entetes
    assert importation.modele(poste, "xlsx")[:2] == b"PK"  # fichier xlsx (zip)


def test_import_csv_avec_erreurs_par_ligne():
    poste = demonstration.POSTE
    csv = ("nom;annees_experience;niveau_etudes;domaine_etudes;themes_projets;certifications;"
           "competence:Python;competence:SQL;entretien:communication\n"
           "Nora (fictive);3,5;5;Informatique;web|api;AWS|Scrum;4;;5\n"
           ";2;5;;;;3;3;3\n"
           "Badr (fictif);deux;5;;;;9;3;3\n"
           "Amine (fictif);1;5;;;;3;3;3\n")
    lignes = importation.lire(csv.encode("utf-8"), "c.csv", poste, noms_existants=["Amine (fictif)"])
    nora, sans_nom, badr, doublon = lignes
    assert nora["erreurs"] == []
    d = nora["donnees"]
    assert d["annees_experience"] == 3.5 and d["projets"][0]["themes"] == ["web", "api"]
    assert d["competences"] == {"Python": 4, "SQL": None, "Git": None, "Docker": None}
    assert d["entretien"]["communication"] == 5 and d["entretien"]["adaptabilite"] is None
    assert "nom manquant" in sans_nom["erreurs"]
    assert any("n'est pas un nombre" in e for e in badr["erreurs"]) and any("Python" in e for e in badr["erreurs"])
    assert "nom déjà utilisé pour ce poste" in doublon["erreurs"]


def test_import_excel():
    import io

    import pandas as pd
    poste = demonstration.POSTE
    tableau = pd.DataFrame([{"nom": "Lina (fictive)", "niveau_etudes": 5, "competence:Python": 4}])
    sortie = io.BytesIO()
    tableau.to_excel(sortie, index=False)
    (ligne,) = importation.lire(sortie.getvalue(), "f.xlsx", poste)
    assert ligne["erreurs"] == [] and ligne["donnees"]["niveau_etudes"] == 5
    assert ligne["donnees"]["competences"]["Python"] == 4


def test_fichier_sans_colonne_nom():
    (ligne,) = importation.lire(b"prenom;age\nx;3\n", "f.csv", demonstration.POSTE)
    assert "colonne « nom » absente" in ligne["erreurs"][0]
