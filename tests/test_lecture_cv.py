"""Tests de la lecture des CV (CV fictifs générés en PDF)."""

import io
import json
import threading
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from reportlab.pdfgen import canvas

from recrutement import demonstration
from recrutement.lecture_cv import (CvIllisible, annees_experience, controler_ia, lire_cv, masquer_contacts)

POSTE = demonstration.POSTE
CV = """Nora Alaoui
Développeuse Python
nora@example.com   +212 600 000 000
Expérience professionnelle
Développeuse web - Société Exemple          01/2021 - 12/2022
Création d'une API pour des données de vente
Stage - Entreprise Fictive                  07/2020 - 12/2020
Formation
Master Génie logiciel, Université Exemple   2018 - 2020
Licence Informatique                        2015 - 2018
Compétences
Python 4/5, SQL (avancé), Git
Certifications
AWS Cloud Practitioner"""


def pdf(texte: str) -> bytes:
    sortie = io.BytesIO()
    page = canvas.Canvas(sortie)
    for i, ligne in enumerate(texte.splitlines()):
        page.drawString(50, 800 - 18 * i, ligne)
    page.save()
    return sortie.getvalue()


def test_lecture_complete_par_regles():
    lu = lire_cv(pdf(CV), POSTE)
    d = lu["donnees"]
    assert lu["nom"] == "Nora Alaoui"
    assert d["competences"] == {"Python": 4, "SQL": 4, "Git": None, "Docker": None}
    assert d["annees_experience"] == 2.5  # les études ne comptent pas
    assert d["niveau_etudes"] == 5 and d["domaine_etudes"] == "Génie logiciel"
    assert d["projets"][0]["themes"] == ["web", "api", "données"]
    assert d["certifications"] == ["AWS"]
    assert set(d["entretien"].values()) == {None}  # jamais déduit d'un CV
    assert "Python" in lu["preuves"] and any("Git" in r for r in lu["remarques"])


def test_rien_n_est_invente():
    lu = lire_cv(pdf("Profil très court\nJe cherche un poste intéressant\nScrum Master, amateur de JavaScript"),
                 {**POSTE, "competences": {"Java": {"niveau": 3, "obligatoire": True}}})
    d = lu["donnees"]
    assert d["competences"] == {"Java": None} and "Java" not in lu["preuves"]
    assert d["annees_experience"] is None and d["niveau_etudes"] is None and d["certifications"] == []


@pytest.mark.parametrize("lignes, attendu", [
    (["Expérience", "A 2020 - 2022", "B 2021 - 2023"], 3.0),           # chevauchement compté une fois
    (["Expérience", "A janvier 2025 – présent"], 1.0),
    (["5 ans d'expérience en développement"], 5.0),
    (["Formation", "Licence 2015 - 2018"], None)])
def test_annees_experience(lignes, attendu):
    assert annees_experience(lignes, date(2025, 12, 31))[0] == attendu


@pytest.mark.parametrize("contenu", [b"pas un pdf", pdf("")])
def test_pdf_illisible(contenu):
    with pytest.raises(CvIllisible):
        lire_cv(contenu, POSTE)


def test_contacts_masques():
    texte = masquer_contacts(CV)
    assert "example.com" not in texte and "600 000 000" not in texte and "01/2021 - 12/2022" in texte


def test_valeur_de_l_ia_sans_preuve_rejetee():
    brut = {"annees_experience": {"valeur": 12, "extrait": "12 ans chez Exemple"},
            "competences": {"Python": {"valeur": 9, "extrait": "Python 4/5"}, "SQL": {"valeur": 4, "extrait": "SQL"}},
            "niveau_etudes": 5}
    lu = controler_ia(brut, CV, POSTE)
    assert lu["donnees"]["annees_experience"] is None      # extrait absent du CV
    assert lu["donnees"]["competences"]["Python"] is None  # hors limites
    assert lu["donnees"]["niveau_etudes"] is None          # aucun extrait
    assert lu["donnees"]["competences"]["SQL"] == 4 and len(lu["remarques"]) == 4


def test_ia_appelee_puis_repli_sur_les_regles(monkeypatch):
    recus, reponses = [], [{"nom": {"valeur": "Nora Alaoui", "extrait": "Nora Alaoui"}}, "pas du JSON"]

    class Faux(BaseHTTPRequestHandler):
        def do_POST(self):
            recus.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            contenu = reponses.pop(0)
            contenu = contenu if isinstance(contenu, str) else json.dumps(contenu)
            corps = json.dumps({"choices": [{"message": {"content": contenu}}]}).encode()
            self.send_response(200)
            self.end_headers()
            self.wfile.write(corps)

        def log_message(self, *args):
            pass

    serveur = HTTPServer(("127.0.0.1", 0), Faux)
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    monkeypatch.setenv("IA_URL", f"http://127.0.0.1:{serveur.server_port}/v1")
    monkeypatch.setenv("IA_MODELE", "essai")
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    try:
        premier, second = lire_cv(pdf(CV), POSTE, True), lire_cv(pdf(CV), POSTE, True)
    finally:
        serveur.shutdown()
    assert premier["lecteur"] == "IA" and premier["nom"] == "Nora Alaoui"
    assert "nora@example.com" not in json.dumps(recus[0])
    assert second["lecteur"] == "règles" and "IA indisponible" in second["remarques"][0]
