"""Tests de la lecture des CV (tous les CV sont fictifs)."""

import io
import json
import threading
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from reportlab.pdfgen import canvas

from cv_controle import CONTROLE, CONTROLE_DIFFICILE, CONTROLE_FINAL
from cv_fictifs import DATE, PROFILS, pdf
from mesurer_cv import comparer, controler, mesurer
from recrutement import base, demonstration
from recrutement.lecture_cv import (CvIllisible, IaIndisponible, annees_experience, appliquer_estimations,
                                    classer_lignes, controler_ia, lire_cv, lire_par_regles, modeles, niveau_annonce)

POSTE = demonstration.POSTE
YASSINE, NORA = PROFILS[0], PROFILS[1]


@pytest.fixture(autouse=True)
def base_temporaire(tmp_path, monkeypatch):
    monkeypatch.setenv("BASE_RECRUTEMENT", str(tmp_path / "test.db"))
    for cle in ("IA_URL", "IA_MODELE", "IA_CLE", "IA_SECOURS"):
        monkeypatch.delenv(cle, raising=False)


def page_blanche() -> bytes:
    sortie = io.BytesIO()
    page = canvas.Canvas(sortie)
    page.showPage()
    page.save()
    return sortie.getvalue()


# --- Lecture par règles ---------------------------------------------------------

def test_fiabilite_par_regles():
    bilan = mesurer()
    taux = {m: justes / total for m, (justes, total) in bilan.items()}
    assert min(taux[m] for m in ("simple", "deux colonnes", "dates à droite")) >= 0.95
    assert taux["anglais"] >= 0.9 and taux["scanné"] >= 0.85
    for lot in (CONTROLE, CONTROLE_DIFFICILE, CONTROLE_FINAL):
        justes, total = controler(cvs=lot)
        assert justes >= 0.95 * total


def test_diplome_en_cours_non_compte_comme_obtenu():
    lu = lire_cv(pdf(YASSINE, "simple"), POSTE, aujourd_hui=DATE)
    assert lu["donnees"]["niveau_etudes"] == 3
    assert any("en cours (Bac+5)" in r for r in lu["remarques"])


def test_niveaux_estimes_sans_jamais_ecarter():
    lu = lire_cv(pdf(YASSINE, "simple"), POSTE, aujourd_hui=DATE)
    assert set(lu["donnees"]["competences"].values()) == {None}
    assert appliquer_estimations(lu, POSTE)["competences"] == {"Python": 3, "SQL": 2, "Git": 3, "Docker": 3}
    exigeant = {**POSTE, "competences": {**POSTE["competences"], "SQL": {"niveau": 4, "obligatoire": True}}}
    assert appliquer_estimations(lu, exigeant)["competences"]["SQL"] is None  # 2 pour 4 aurait donné un veto


@pytest.mark.parametrize("ligne, attendu", [
    ("Python 4/5", 4), ("Python : avancé", 4), ("Maîtrise de Python", 4), ("Bon niveau en Python", 3),
    ("Python 80 %", 4), ("Python ★★★★☆", 4), ("Python (advanced)", 4), ("Python, SQL : expert", None),
    ("Python, bases de données", None), ("CPython 4/5", None)])
def test_niveau_annonce(ligne, attendu):
    assert niveau_annonce(ligne, "Python") == attendu


@pytest.mark.parametrize("lignes, attendu", [
    (["Expérience", "A 2020 - 2022", "B 2021 - 2023"], 3.0),  # chevauchement compté une fois
    (["Expérience", "A janvier 2025 – présent"], 1.0),
    (["Projets et expériences", "A depuis 2023"], 3.0),
    (["Work experience", "A 1er juillet 2023 - 31 août 2023"], 0.2),
    (["Expérience", "Stage de 3 mois, 2023"], 0.2),
    (["5 ans d'expérience en développement"], 5.0),
    (["Expérience", "A 2023"], None),
    (["Formation", "Licence 2015 - 2018"], None)])
def test_annees_experience(lignes, attendu):
    annees, _, incompletes = annees_experience(classer_lignes("\n".join(lignes)), date(2025, 12, 31))
    assert annees == attendu
    assert bool(incompletes) == (lignes[-1] == "A 2023")


def test_rien_n_est_invente():
    texte = "Développeur Python\nNora Alaoui\nExpérience\nEncadrement d'un doctorat, amatrice de JavaScript"
    lu = lire_par_regles(texte, {**POSTE, "competences": {"Java": {"niveau": 3, "obligatoire": True}}})
    d = lu["donnees"]
    assert lu["nom"] == "Nora Alaoui"  # et non le métier écrit au-dessus
    assert d["competences"] == {"Java": None} and "Java" not in lu["estimations"]
    assert d["niveau_etudes"] is None and d["annees_experience"] is None and d["certifications"] == []
    assert set(d["entretien"].values()) == {None}


def test_pdf_illisible():
    with pytest.raises(CvIllisible, match="pas un PDF"):
        lire_cv(b"pas un pdf", POSTE)
    with pytest.raises(CvIllisible, match="aucun texte"):
        lire_cv(page_blanche(), POSTE)


def test_cv_scanne_lu_par_ocr_sans_ia():
    lu = lire_cv(pdf(NORA, "scanné"), POSTE, aujourd_hui=DATE)
    justes = [juste for juste, _, _ in comparer(lu, NORA["reponses"]).values()]
    assert lu["lecteur"] == "règles et OCR" and "OCR" in lu["remarques"][0]
    assert sum(justes) >= 0.8 * len(justes)


# --- Lecture par IA (faux serveur) ------------------------------------------------

REPONSE = {
    "nom": "Nora El Amrani",
    "experiences": [
        {"intitule": "Développeuse Python", "debut": "2023-01", "fin": "present", "extrait": "Janvier 2023 - Présent"},
        {"intitule": "Développeuse", "debut": "2021-01", "fin": "2022-12", "extrait": "Janvier 2021 - Décembre 2022"}],
    "diplomes": [{"niveau": 5, "domaine": "Génie logiciel", "en_cours": False, "extrait": "Master Génie logiciel"}],
    "competences": [{"nom": "Python", "niveau": 5, "usage": "experience", "extrait": "Python : expert"},
                    {"nom": "SQL", "niveau": 4, "usage": "liste", "extrait": "SQL : avancé"},
                    {"nom": "Git", "niveau": 3, "usage": "liste", "extrait": "Git : intermédiaire"},
                    {"nom": "Docker", "niveau": None, "usage": "experience", "extrait": "livrée avec Docker"}],
    "themes": [{"nom": "web", "extrait": "Application web"}, {"nom": "api", "extrait": "API de réservation"}],
    "certifications": [{"nom": "AWS Certified Developer", "extrait": "AWS Certified Developer"},
                       {"nom": "Professional Scrum Master I", "extrait": "Professional Scrum Master I"}]}


@pytest.fixture
def faux_serveur(monkeypatch):
    """Serveur local : renvoie les réponses programmées et garde les requêtes reçues."""
    recus, reponses = [], []

    class Faux(BaseHTTPRequestHandler):
        def do_POST(self):
            corps = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            recus.append((self.path, self.headers.get("Authorization"), corps))
            code, contenu = reponses.pop(0)
            self.send_response(code)
            self.end_headers()
            contenu = contenu if isinstance(contenu, str) else json.dumps(contenu)
            self.wfile.write(json.dumps({"choices": [{"message": {"content": contenu}}]}).encode())

        def log_message(self, *args):
            pass

    serveur = HTTPServer(("127.0.0.1", 0), Faux)
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    monkeypatch.setenv("IA_URL", f"http://127.0.0.1:{serveur.server_port}/v1beta/openai/")
    monkeypatch.setenv("IA_MODELE", "essai")
    monkeypatch.setenv("IA_CLE", "cle-secrete")
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    yield recus, reponses
    serveur.shutdown()


def test_ia_recoit_texte_et_images_et_remplit_le_formulaire(faux_serveur):
    recus, reponses = faux_serveur
    reponses.append((200, REPONSE))
    lu = lire_cv(pdf(NORA, "deux colonnes"), POSTE, True, DATE)
    assert lu["lecteur"] == "IA (essai)"
    assert all(juste for juste, _, _ in comparer(lu, NORA["reponses"]).values())
    chemin, cle, corps = recus[0]
    assert chemin == "/v1beta/openai/chat/completions" and cle == "Bearer cle-secrete"
    texte, image = corps["messages"][1]["content"]
    assert "Nora".upper() in texte["text"] and image["image_url"]["url"].startswith("data:image/jpeg;base64,")
    assert corps["response_format"]["type"] == "json_schema"


def test_ia_lit_un_cv_scanne_et_le_signale(faux_serveur):
    faux_serveur[1].append((200, REPONSE))
    lu = lire_cv(pdf(NORA, "scanné"), POSTE, True, DATE)
    assert lu["donnees"]["annees_experience"] == 6.0 and "scanné" in lu["remarques"][0]


@pytest.mark.parametrize("code, contenu, message", [
    (429, "", "quota"), (400, "", "clé refusée"), (200, "pas du JSON", "illisible"), (200, "[1]", "illisible")])
def test_panne_de_l_ia_repli_sur_les_regles(faux_serveur, code, contenu, message):
    faux_serveur[1].extend([(code, contenu)] * 2)
    lu = lire_cv(pdf(NORA, "simple"), POSTE, True, DATE)
    assert lu["lecteur"] == "règles" and message in lu["remarques"][0]
    assert "cle-secrete" not in json.dumps(lu)
    with pytest.raises(IaIndisponible):
        lire_cv(pdf(NORA, "simple"), POSTE, True, DATE, repli=False)


def test_surcharge_passagere_nouvel_essai(faux_serveur, monkeypatch):
    monkeypatch.setattr("recrutement.lecture_cv.time.sleep", lambda s: None)
    recus, reponses = faux_serveur
    reponses.extend([(503, ""), (503, ""), (200, REPONSE)])
    assert lire_cv(pdf(NORA, "simple"), POSTE, True, DATE)["lecteur"] == "IA (essai)"
    assert len(recus) == 3


@pytest.mark.parametrize("pannes", [[503] * 3, [429], [404]])
def test_modele_de_secours(faux_serveur, monkeypatch, pannes):
    monkeypatch.setattr("recrutement.lecture_cv.time.sleep", lambda s: None)
    monkeypatch.setenv("IA_SECOURS", "secours")
    recus, reponses = faux_serveur
    reponses.extend([(code, "") for code in pannes] + [(200, REPONSE)])
    assert lire_cv(pdf(NORA, "simple"), POSTE, True, DATE)["lecteur"] == "IA (secours)"
    assert recus[-1][2]["model"] == "secours"


def test_surcharge_durable_et_cle_refusee(faux_serveur, monkeypatch):
    monkeypatch.setattr("recrutement.lecture_cv.time.sleep", lambda s: None)
    monkeypatch.setenv("IA_SECOURS", "secours")
    recus, reponses = faux_serveur
    reponses.extend([(503, "")] * 6)
    assert "surchargé" in lire_cv(pdf(NORA, "simple"), POSTE, True, DATE)["remarques"][0]
    reponses.append((401, ""))
    lire_cv(pdf(NORA, "simple"), POSTE, True, DATE)
    assert len(recus) == 7  # inutile d'insister avec une clé refusée


def test_secours_gemini_par_defaut(monkeypatch):
    monkeypatch.setenv("IA_URL", "https://generativelanguage.googleapis.com/v1beta/openai")
    monkeypatch.setenv("IA_MODELE", "gemini-3.5-flash")
    assert modeles() == ["gemini-3.5-flash", "gemini-3.1-flash-lite", "gemini-2.5-flash"]


def test_valeurs_de_l_ia_sans_preuve_ou_mal_formees_rejetees():
    brut = {"nom": "Nom Inventé", "experiences": [{"debut": "2010-01", "fin": "2020-01", "extrait": "dix ans chez X"},
                                                  {"debut": "2023", "fin": None, "extrait": "Python 4/5"}, "texte"],
            "diplomes": [{"niveau": 12, "domaine": "x", "en_cours": False, "extrait": "Python 4/5"}],
            "competences": [{"nom": "Python", "niveau": 9, "usage": "???", "extrait": "Python 4/5"},
                            {"nom": "Cobol", "niveau": 5, "usage": "liste", "extrait": "Python 4/5"}],
            "themes": None, "certifications": [{"nom": None, "extrait": "Python 4/5"}]}
    lu = controler_ia(brut, "Compétences\nPython 4/5", POSTE, DATE)
    d = lu["donnees"]
    assert lu["nom"] == "" and d["annees_experience"] is None and d["niveau_etudes"] is None
    assert d["competences"]["Python"] is None and lu["estimations"] == {"Python": 2}
    assert d["certifications"] == [] and any("introuvable" in r for r in lu["remarques"])


def test_domaines_connus_sans_base(monkeypatch):
    """La lecture n'utilise pas les valeurs saisies par d'autres utilisateurs."""
    monkeypatch.setattr(base, "postes", lambda *a: pytest.fail("la base ne doit pas être lue"))
    assert lire_cv(pdf(NORA, "simple"), POSTE, aujourd_hui=DATE)["donnees"]["domaine_etudes"] == "Génie logiciel"
