"""Tests de non-régression : formulaire, notes neutres, accents, suppression, sessions simultanées."""

import subprocess
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from recrutement import base, demonstration, importation
from recrutement.evaluation import QUALITES, correspond, evaluer_experience, evaluer_formation, evaluer_technique

RACINE = Path(__file__).parent.parent
POSTE = demonstration.POSTE


@pytest.fixture(autouse=True)
def base_temporaire(tmp_path, monkeypatch):
    monkeypatch.setenv("BASE_RECRUTEMENT", str(tmp_path / "test.db"))


def test_enregistrer_sans_changement_ne_modifie_pas_le_candidat():
    poste_id = demonstration.charger()
    c = base.candidats(poste_id)[0]
    base.modifier_candidat(c["id"], c["nom"], {**c, "annees_experience": None, "niveau_etudes": None,
                                               "entretien": {q: None for q in QUALITES}})
    avant = base.candidats(poste_id)[0]
    source = (RACINE / "app.py").read_text(encoding="utf-8").split("st.set_page_config")[0]
    source = source.replace("Path(__file__).parent", f"Path({str(RACINE)!r})")
    page = AppTest.from_string(source + f"\nformulaire_candidat(base.poste({poste_id}), "
                                        f"base.candidats({poste_id})[0])\n", default_timeout=60).run()
    assert not page.exception
    next(b for b in page.button if b.label == "Enregistrer le candidat").click().run()
    assert base.candidats(poste_id)[0] == avant


def test_les_pages_s_ouvrent():
    page = AppTest.from_file(str(RACINE / "app.py"), default_timeout=60).run()
    assert not page.exception


def test_domaine_vide_donne_une_note_neutre():
    vide = {"annees_experience": None, "projets": [{"themes": []}], "niveau_etudes": None, "domaine_etudes": "",
            "certifications": []}
    for evaluer in (evaluer_experience, evaluer_formation):
        resultat = evaluer(POSTE, vide)
        assert resultat["note"] == 50.0 and resultat["reserves"] == []


def test_cacher_une_faiblesse_ne_rapporte_plus():
    def note(python):
        return evaluer_technique(POSTE, {"competences": {"Python": python, "SQL": 4, "Git": 4, "Docker": 3}})["note"]
    assert note(1) < note(None) < note(3)


def test_csv_excel_francais():
    csv = "nom;domaine_etudes\nHélène;Génie logiciel\n"
    for encodage in ("cp1252", "utf-8", "utf-8-sig"):
        (ligne,) = importation.lire(csv.encode(encodage), "f.csv", POSTE)
        assert ligne["nom"] == "Hélène" and ligne["donnees"]["domaine_etudes"] == "Génie logiciel"


@pytest.mark.parametrize("a, b, attendu", [
    ("CFA niveau 1", "CFA niveau 2", False), ("Réseaux", "Réseaux sociaux", False), ("Python", "Python 3", True),
    ("IA", "Intelligence artificielle", True), ("ML", "Machine learning", True)])
def test_correspondances(a, b, attendu):
    assert correspond(a, b) == attendu


def test_nom_en_double_refuse():
    poste_id = demonstration.charger()
    c = base.candidats(poste_id)[0]
    with pytest.raises(base.DonneesInvalides):
        base.ajouter_candidat(poste_id, c["nom"].upper(), c)
    base.modifier_candidat(c["id"], c["nom"], c)  # garder son propre nom reste permis


def test_supprimer_un_candidat_l_efface_des_sessions():
    poste_id = demonstration.charger()
    subprocess.run([sys.executable, str(RACINE / "lancer_session.py"), str(poste_id)], check=True,
                   capture_output=True, timeout=90)
    c = base.candidats(poste_id)[0]
    base.supprimer("candidats", c["id"])
    s = base.sessions()[0]
    assert c["nom"] not in s["noms"].values() and s["profils"][f"C{c['id']}"]["competences"] == {}
    assert f"C{c['id']}" in s["votes"]["technique"]  # le résultat reste explicable


def test_sessions_simultanees():
    postes = [demonstration.charger() for _ in range(3)]
    lances = [subprocess.Popen([sys.executable, str(RACINE / "lancer_session.py"), str(p)], stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True) for p in postes]
    for processus in lances:
        sortie, _ = processus.communicate(timeout=90)
        assert processus.returncode == 0, sortie
    assert len(base.sessions()) == 3


def test_competence_en_double_refusee():
    niveau = {"niveau": 3, "obligatoire": False}
    with pytest.raises(base.DonneesInvalides, match="deux fois"):
        base.ajouter_poste("Testeur", {**POSTE, "competences": {"Selenium": niveau, "selenium": niveau}})


def test_supprimer_une_session():
    session = base.enregistrer_session("Poste", {"noms": {}})
    base.enregistrer_decision(session, None, "essai", None, "pondere")
    base.supprimer("sessions", session)
    assert base.sessions() == [] and base.decisions(session) == []
